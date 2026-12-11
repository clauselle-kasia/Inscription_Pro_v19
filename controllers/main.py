import logging
import re

from odoo import _, http
from odoo.exceptions import UserError
from odoo.http import request

from odoo.addons.auth_signup.controllers.main import AuthSignupHome

_logger = logging.getLogger(__name__)

# Paramètres du formulaire absents de la liste d'origine d'Odoo
EXTRA_PARAMS = (
    'customer_type', 'civilite', 'prenom', 'nom', 'confirm_login',
    'pro_siret', 'pro_phone', 'pro_metier', 'pro_fonction',
    'pro_fonction_detail', 'pro_enseigne', 'pro_website',
)


class SignupPending(Exception):
    """Inscription enregistrée mais en attente : aucune connexion à ouvrir."""


class ParadisSignupHome(AuthSignupHome):

    @http.route()
    def web_auth_signup(self, *args, **kw):
        try:
            return super().web_auth_signup(*args, **kw)
        except SignupPending:
            return request.redirect('/signup/pending')

    # ------------------------------------------------------------------
    # Contexte de rendu
    # ------------------------------------------------------------------
    def get_auth_signup_qcontext(self):
        qcontext = super().get_auth_signup_qcontext()
        for key in EXTRA_PARAMS:
            if key in request.params:
                qcontext[key] = (request.params[key] or '').strip()
        qcontext['pro_metiers'] = request.env['paradis.pro.metier'].sudo().search([])
        groups = {}
        for fonction in request.env['paradis.pro.fonction'].sudo().search([]):
            groups.setdefault(fonction.group_name or False, []).append(fonction)
        qcontext['pro_fonction_groups'] = list(groups.items())
        return qcontext

    # ------------------------------------------------------------------
    # Page d'attente
    # ------------------------------------------------------------------
    @http.route('/signup/pending', type='http', auth='public', website=True,
                sitemap=False)
    def signup_pending(self, **kw):
        return request.render('inscription_pro.signup_pending_page')

    # ------------------------------------------------------------------
    # Inscription
    # ------------------------------------------------------------------
    def do_signup(self, qcontext, do_login=True):
        if qcontext.get('token'):  # invitation : flux standard
            return super().do_signup(qcontext, do_login=do_login)

        metier, fonction = self._check_signup_extra(qcontext)
        email = (qcontext.get('login') or '').strip().lower()
        qcontext['login'] = email
        qcontext['name'] = '%s %s' % (qcontext['prenom'], qcontext['nom'])

        users = request.env['res.users'].sudo().with_context(active_test=False)
        if users.search_count([('login', '=', email)]):
            raise UserError(_("Un compte existe déjà avec cette adresse e-mail."))

        # Particulier : flux standard
        if qcontext['customer_type'] == 'b2c':
            super().do_signup(qcontext, do_login=do_login)
            self._complete_partner(email, {'customer_type': 'b2c', 'civilite': qcontext['civilite']})
            return

        pro_vals = self._pro_vals(qcontext, fonction)
        pro_vals['civilite'] = qcontext['civilite']

        # Professionnel : filtrage des concurrents (aucun compte créé)
        competitor = request.env['paradis.competitor'].find_match(
            siret=qcontext['pro_siret'], website=qcontext.get('pro_website'),
            enseigne=qcontext['pro_enseigne'], email=email)
        if competitor:
            partner = request.env['res.partner'].sudo().create(dict(
                pro_vals, name=qcontext['name'], email=email,
                pro_status='competitor', pro_competitor_id=competitor.id))
            self._finish_pending(partner)

        # Professionnel : métier nécessitant une validation manuelle
        if metier.manual_validation:
            values = self._prepare_signup_values(qcontext)
            request.env['res.users'].sudo().signup(values)
            user = users.search([('login', '=', email)], limit=1)
            user.write({'active': False})
            partner = user.partner_id
            partner.write(dict(pro_vals, active=True, pro_status='pending'))
            self._finish_pending(partner)

        # Professionnel : validation automatique (flux standard)
        super().do_signup(qcontext, do_login=do_login)
        self._complete_partner(email, dict(pro_vals, pro_status='approved'))

    # ------------------------------------------------------------------
    # Utilitaires
    # ------------------------------------------------------------------
    def _check_signup_extra(self, qcontext):
        """Valide les champs ajoutés. Retourne (métier, fonction) ou (None, None)."""
        if qcontext.get('civilite') not in ('mr', 'mme'):
            raise UserError(_("Veuillez choisir votre civilité."))
        if not qcontext.get('prenom') or not qcontext.get('nom'):
            raise UserError(_("Le nom et le prénom sont obligatoires."))
        if qcontext.get('customer_type') not in ('b2c', 'b2b'):
            raise UserError(_("Veuillez choisir un type de client."))
        login = (qcontext.get('login') or '').strip().lower()
        if login != (qcontext.get('confirm_login') or '').strip().lower():
            raise UserError(_("Les deux adresses e-mail ne correspondent pas."))
        if qcontext['customer_type'] == 'b2c':
            return None, None

        siret = re.sub(r'\s', '', qcontext.get('pro_siret') or '')
        if not re.fullmatch(r'\d{14}', siret):
            raise UserError(_("Le numéro SIRET doit comporter 14 chiffres sans espace."))
        qcontext['pro_siret'] = siret
        for key, label in (('pro_phone', _("le numéro de téléphone")),
                           ('pro_enseigne', _("le nom de l'enseigne"))):
            if not qcontext.get(key):
                raise UserError(_("Veuillez renseigner %s.") % label)
        metier = self._get_record('paradis.pro.metier', qcontext.get('pro_metier'))
        if not metier:
            raise UserError(_("Veuillez sélectionner votre métier."))
        fonction = self._get_record('paradis.pro.fonction', qcontext.get('pro_fonction'))
        if not fonction:
            raise UserError(_("Veuillez sélectionner votre fonction."))
        if fonction.needs_detail and not qcontext.get('pro_fonction_detail'):
            raise UserError(_("Veuillez préciser votre fonction."))
        return metier, fonction

    @staticmethod
    def _get_record(model, value):
        try:
            return request.env[model].sudo().browse(int(value)).exists()
        except (TypeError, ValueError):
            return request.env[model].browse()

    @staticmethod
    def _pro_vals(qcontext, fonction):
        detail = qcontext.get('pro_fonction_detail') or False
        return {
            'customer_type': 'b2b',
            'pro_siret': qcontext['pro_siret'],
            'phone': qcontext['pro_phone'],
            'website': qcontext.get('pro_website') or False,
            'pro_enseigne': qcontext['pro_enseigne'],
            'pro_metier_id': int(qcontext['pro_metier']),
            'pro_fonction_id': fonction.id,
            'pro_fonction_detail': detail,
            'function': detail or fonction.name,
        }

    @staticmethod
    def _complete_partner(email, vals):
        users = request.env['res.users'].sudo().with_context(active_test=False)
        user = users.search([('login', '=', email)], limit=1)
        user.partner_id.write(vals)

    @staticmethod
    def _finish_pending(partner):
        """Envoie l'e-mail de confirmation puis interrompt le flux standard."""
        template = request.env.ref(
            'inscription_pro.mail_template_pro_pending', raise_if_not_found=False)
        if template:
            try:
                template.sudo().send_mail(partner.id, force_send=True)
            except Exception:
                _logger.exception("Envoi de l'e-mail de confirmation impossible")
        raise SignupPending()
