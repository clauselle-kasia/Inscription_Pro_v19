from odoo import _, fields, models
from odoo.exceptions import UserError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    civilite = fields.Selection(
        [('mr', 'M.'), ('mme', 'Mme')], string='Civilité')
    customer_type = fields.Selection(
        [('b2c', 'Particulier'), ('b2b', 'Professionnel')],
        string='Type de client', tracking=True)
    pro_status = fields.Selection(
        [('pending', 'En attente de validation'),
         ('competitor', 'Concurrent à examiner'),
         ('approved', 'Accès validé'),
         ('refused', 'Accès refusé')],
        string="Statut de l'accès pro", tracking=True, copy=False)
    pro_siret = fields.Char(string="N° SIRET / enregistrement entreprise")
    pro_enseigne = fields.Char(string="Nom de l'enseigne")
    pro_metier_id = fields.Many2one('paradis.pro.metier', string='Métier')
    pro_fonction_id = fields.Many2one('paradis.pro.fonction', string='Fonction')
    pro_fonction_detail = fields.Char(string='Fonction (précisée)')
    pro_competitor_id = fields.Many2one(
        'paradis.competitor', string='Concurrent détecté', copy=False)

    def action_pro_approve(self):
        users = self.env['res.users'].sudo().with_context(active_test=False)
        template = self.env.ref(
            'inscription_pro.mail_template_pro_approved', raise_if_not_found=False)
        for partner in self:
            user = users.search([('partner_id', '=', partner.id)], limit=1)
            if not user:
                raise UserError(_(
                    "Ce contact n'a pas encore de compte. Utilisez d'abord "
                    "Action > « Accorder l'accès au portail », puis validez."))
            user.write({'active': True})
            partner.sudo().write({'active': True, 'pro_status': 'approved'})
            if template:
                template.send_mail(partner.id)
        return True

    def action_pro_refuse(self):
        self.write({'pro_status': 'refused'})
        return True
