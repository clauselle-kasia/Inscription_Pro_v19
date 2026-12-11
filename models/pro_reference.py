from odoo import fields, models


class ParadisProMetier(models.Model):
    _name = 'paradis.pro.metier'
    _description = 'Métier professionnel'
    _order = 'sequence, id'

    name = fields.Char(string='Métier', required=True, translate=True)
    sequence = fields.Integer(default=10)
    manual_validation = fields.Boolean(
        string='Validation manuelle',
        help="Si coché, l'inscription reste en attente jusqu'à validation par l'équipe.")
    active = fields.Boolean(default=True)


class ParadisProFonction(models.Model):
    _name = 'paradis.pro.fonction'
    _description = 'Fonction professionnelle'
    _order = 'sequence, id'

    name = fields.Char(string='Fonction', required=True, translate=True)
    sequence = fields.Integer(default=10)
    group_name = fields.Char(string='Groupe', translate=True)
    needs_detail = fields.Boolean(
        string='À préciser',
        help="Si coché, le visiteur doit préciser sa fonction dans un champ libre.")
    active = fields.Boolean(default=True)
