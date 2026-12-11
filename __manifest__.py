{
    'name': 'Paradis des Noix - Inscription professionnelle',
    'version': '19.0.1.0.0',
    'summary': "Formulaire d'inscription B2C / B2B, validation manuelle, filtrage des concurrents",
    'category': 'Website',
    'depends': ['auth_signup', 'website', 'contacts', 'mail'],
    'data': [
        'security/ir.model.access.csv',
        'data/paradis.pro.metier.csv',
        'data/paradis.pro.fonction.csv',
        'data/mail_templates.xml',
        'views/partner_views.xml',
        'views/signup_templates.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'inscription_pro/static/src/interactions/signup.js',
        ],
    },
    'author': 'KASIA',
    'license': 'LGPL-3',
    'installable': True,
    'application': True,
}
