import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";

/** Affiche les champs professionnels et vérifie la confirmation de l'e-mail. */
export class ParadisSignup extends Interaction {
    static selector = ".oe_signup_form";
    dynamicContent = {
        "#customer_type": { "t-on-change": this.refresh },
        "#pro_fonction": { "t-on-change": this.refresh },
        "#login": { "t-on-input": this.checkEmails },
        "#confirm_login": { "t-on-input": this.checkEmails },
    };

    start() {
        this.refresh();
    }

    refresh() {
        const type = this.el.querySelector("#customer_type");
        const block = this.el.querySelector("#pro_fields");
        if (!type || !block) {
            return;
        }
        const isPro = type.value === "b2b";
        block.classList.toggle("d-none", !isPro);
        for (const input of block.querySelectorAll("[data-pro-required]")) {
            input.required = isPro;
        }

        const fonction = block.querySelector("#pro_fonction");
        const needsDetail = isPro && fonction.selectedOptions[0]?.dataset.detail === "1";
        block.querySelector("#pro_fonction_detail_wrap").classList.toggle("d-none", !needsDetail);
        block.querySelector("#pro_fonction_detail").required = needsDetail;

        // Un champ masqué ne doit pas bloquer l'envoi d'un particulier
        block.querySelector("#pro_siret").disabled = !isPro;
    }

    checkEmails() {
        const email = this.el.querySelector("#login");
        const confirm = this.el.querySelector("#confirm_login");
        if (!email || !confirm) {
            return;
        }
        const same = email.value.trim().toLowerCase() === confirm.value.trim().toLowerCase();
        confirm.setCustomValidity(same ? "" : "Les deux adresses e-mail ne correspondent pas.");
    }
}

registry.category("public.interactions").add("inscription_pro.signup", ParadisSignup);
