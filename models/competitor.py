import re

from odoo import api, fields, models


class ParadisCompetitor(models.Model):
    _name = 'paradis.competitor'
    _description = 'Concurrent'
    _order = 'name'

    name = fields.Char(string='Nom du concurrent', required=True)
    website = fields.Char(string='Site internet')
    siret = fields.Char(string="SIRET / n° d'enregistrement")
    notes = fields.Text(string='Autres informations')
    active = fields.Boolean(default=True)

    @api.model
    def _normalize_siret(self, value):
        return re.sub(r'\D', '', value or '')

    @api.model
    def _normalize_domain(self, value):
        value = (value or '').strip().lower()
        value = re.sub(r'^[a-z]+://', '', value)
        value = re.sub(r'^www\.', '', value)
        return value.split('/')[0]

    @api.model
    def find_match(self, siret=None, website=None, enseigne=None, email=None):
        """Retourne le concurrent correspondant (SIRET, domaine du site ou de
        l'e-mail, nom de l'enseigne), sinon un recordset vide."""
        siret = self._normalize_siret(siret)
        domain = self._normalize_domain(website)
        email_domain = (email or '').split('@')[-1].strip().lower()
        name = (enseigne or '').strip().lower()
        for competitor in self.sudo().search([]):
            if siret and siret == self._normalize_siret(competitor.siret):
                return competitor
            comp_domain = self._normalize_domain(competitor.website)
            if comp_domain and comp_domain in (domain, email_domain):
                return competitor
            if name and name == (competitor.name or '').strip().lower():
                return competitor
        return self.browse()
