from flask import flash, render_template, request, session
from flask_babel import gettext as _

from ..application import app
from ..models.models import execute_odoo_command
from ..models.res_company import get_current_company
from ..models.res_partner import (
    check_email,
    check_first_name,
    check_last_name,
    check_password,
    check_phone,
    get_current_partner,
    get_current_partner_id,
    partner_domain,
)
from ..tools.auth import logout, requires_auth, requires_connection
from ..tools.web import redirect_url_for


# ############################################################################
# Account Route
# ############################################################################
@app.route("/account", methods=["GET", "POST"])
@requires_auth
def account():
    incorrect_data = False
    vals = {}
    # Load all countries
    countries_list = execute_odoo_command(
        "res.country",
        "browse_by_search",
        [],
    )
    country_id = get_current_partner(force_reload=True).country_id

    # POST : Submit form
    if request.method == "POST":
        # ======= CHANGE PASSWORD
        if request.form["submit_button"] == "submit_button_password":
            # Check Password
            password, error_message = check_password(request.form["password_1"])
            if error_message:
                incorrect_data = True
                flash(error_message, "danger")
            else:
                vals.update({"eshop_password": password})

            if not incorrect_data:
                execute_odoo_command(
                    "res.partner", "update_from_eshop", get_current_partner_id(), vals
                )
                flash(
                    _("Password updated successfully."),
                    "success",
                )

        # ======= CHANGE DATAS
        else:
            # Check Phone
            phone, error_message = check_phone(request.form["phone"])
            if error_message and phone:
                incorrect_data = True
                flash(error_message, "danger")

            # Check Mobile
            mobile, error_message = check_phone(request.form["mobile"])
            if error_message and mobile:
                incorrect_data = True
                flash(error_message, "danger")

            if not incorrect_data:
                vals.update(
                    {
                        "street": request.form["street"],
                        "street2": request.form["street2"],
                        "zip": request.form["zip"],
                        "city": request.form["city"],
                        "country_id": request.form["country_id"],
                        "phone": phone,
                        "mobile": mobile,
                    }
                )
                country_id = request.form["country_id"]
                execute_odoo_command(
                    "res.partner", "update_from_eshop", get_current_partner_id(), vals
                )
                flash(
                    _("Account Datas updated successfully."),
                    "success",
                )
                if request.form["submit_button"] == "update":
                    pass  # do nothing
                elif request.form["submit_button"] == "update_then_payment":
                    return redirect_url_for("payment")

    # Handle country in select list of account page
    actual_country = execute_odoo_command(
        "res.country",
        "browse_by_search",
        [("id", "=", country_id)],
    )

    partner = get_current_partner(force_reload=True)
    # Handle case : customer needs to complete address to pay online
    address_required = request.args.getlist("address_required")

    return render_template(
        "account.html",
        partner=partner,
        countries_list=countries_list,
        actual_country=actual_country,
        address_required=address_required,
    )


@app.route("/account_wallet")
@requires_auth
def account_wallet():
    partner = get_current_partner()
    res_partner_bank = execute_odoo_command(
        "res.partner.bank",
        "browse_by_search",
        [
            ("partner_id", "=", partner.id),
        ],
    )
    return render_template("account_wallet.html", res_partner_bank=res_partner_bank)


# ############################################################################
# Orders Route
# ############################################################################
@app.route("/orders")
@requires_auth
def orders():
    orders = execute_odoo_command(
        "sale.order",
        "browse_by_search",
        [
            partner_domain("partner_id"),
            ("state", "not in", ("draft", "cancel")),
        ],
    )
    return render_template("orders.html", orders=orders)


# ############################################################################
# Invoices Route
# ############################################################################
@app.route("/invoices")
@requires_auth
def invoices():
    partner_id = get_current_partner_id()
    # Search method (instead of browse_by_search) avoid to browse
    # every fields that needs more user access or can be linked
    # to other module and complexity
    # Side effect : load object on view and add inherit models with eshop_mixin
    invoices = execute_odoo_command(
        "account.move",
        "search",
        [
            ("partner_id", "=", partner_id),
            ("state", "not in", ("draft", "cancel")),
            ("invoice_user_id", "!=", False),
        ],
    )
    return render_template("invoices.html", invoices=invoices)


# ############################################################################
# Auth Route
# ############################################################################
@app.route("/login.html/", defaults={"email": False}, methods=["GET", "POST"])
@app.route("/login.html/<string:email>", methods=["GET", "POST"])
@requires_connection
def login_view(email=False):
    if request.form.get("login", False):
        # Authentication asked
        partner_id = execute_odoo_command(
            "res.partner",
            "eshop_login",
            request.form["login"],
            request.form["password"],
        )
        if partner_id:
            session["partner_id"] = partner_id
            return redirect_url_for("home_logged")
        else:
            flash(_("Login/password incorrects"), "danger")
    return render_template("login.html", email=email)


@app.route("/logout.html")
@requires_connection
def logout_view():
    logout()
    return redirect_url_for("home")


@app.route("/register.html", methods=["GET", "POST"])
@requires_connection
def register():  # noqa: C901
    # Check if the operation is possible
    company = get_current_company()

    # Load all countries
    countries_list = execute_odoo_command(
        "res.country",
        "browse_by_search",
        [],
    )

    if not company.eshop_register_allowed or get_current_partner():
        return redirect_url_for("home")

    if len(request.form) == 0:
        return render_template("register.html", countries_list=countries_list)

    incorrect_data = False
    # Check First Name
    first_name, error_message = check_first_name(request.form["first_name"])
    if error_message:
        incorrect_data = True
        flash(error_message, "danger")

    # Check Last Name
    last_name, error_message = check_last_name(request.form["last_name"])
    if error_message:
        incorrect_data = True
        flash(error_message, "danger")

    # Check email
    email, error_message = check_email(request.form.get("email", False))
    if error_message:
        incorrect_data = True
        flash(error_message, "danger")
    elif email:
        partner_ids = execute_odoo_command(
            "res.partner", "search", [("email", "=", email)]
        )
        if len(partner_ids) > 1:
            incorrect_data = True
            flash(
                _(
                    "The '%(email)s' field is already used."
                    "Please ask your seller to fix the problem.",
                    email=email,
                ),
                "danger",
            )
        elif len(partner_ids) == 1:
            incorrect_data = True
            partner = execute_odoo_command("res.partner", "browse", partner_ids)[0]
            if partner.eshop_state == "enabled":
                flash(
                    _(
                        "The '%(email)s' field is already associated to an"
                        " active account. Please click 'Recover Password',"
                        " if your forgot your credentials.",
                        email=email,
                    ),
                    "danger",
                )
            elif partner.eshop_state == "email_to_confirm":
                flash(
                    _(
                        "The '%(email)s' field is already associated to an"
                        " account. Please finish the process to create an"
                        " account, by clicking on the link you received "
                        " by email.",
                        email=email,
                    ),
                    "danger",
                )
            else:
                flash(
                    _(
                        "The '%(email)s' field is already associated to an"
                        " inactive account. Please ask your seller to activate"
                        " your account.",
                        email=email,
                    ),
                    "danger",
                )

    # Check Phone
    phone, error_message = check_phone(request.form["phone"])
    if error_message and phone:
        incorrect_data = True
        flash(error_message, "danger")

    # Check Mobile
    mobile, error_message = check_phone(request.form["mobile"])
    if error_message and mobile:
        incorrect_data = True
        flash(error_message, "danger")

    # Check password
    password, error_message = check_password(request.form["password_1"])
    if error_message:
        incorrect_data = True
        flash(error_message, "danger")

    # Check if user is human
    # Field and variable names are voluntarily misleading
    # Works as a lure, because only bots can see the checkbox
    is_human = request.form.get("is_human")
    if is_human:
        incorrect_data = True

    if not incorrect_data:
        # Registration is over
        execute_odoo_command(
            "res.partner",
            "create_from_eshop",
            {
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "street": request.form["street"],
                "street2": request.form["street2"],
                "zip": request.form["zip"],
                "city": request.form["city"],
                "country_id": request.form["country_id"],
                "phone": phone,
                "mobile": mobile,
                "eshop_password": password,
            },
        )
        flash(
            _(
                "The registration is complete. Please check your mail box"
                " '%(email)s' and click on the link you received to activate"
                " your account.",
                email=email,
            ),
            "success",
        )
        return render_template("home.html")
    elif is_human:
        execute_odoo_command(
            "eshop.fake.account", "eshop_log_fake_account", {"form_data": request.form}
        )
        return render_template("home.html")
    else:
        return render_template("register.html")


@app.route("/activate_account/<int:id>/<string:email>", methods=["GET"])
@requires_connection
def activate_account(id, email):
    result = execute_odoo_command("res.partner", "eshop_email_confirm", id, email)
    if result == "partner_not_found":
        flash(_("The validation process failed."), "danger")
        return redirect_url_for("home")

    if result == "bad_email":
        flash(_("Your email was not found."), "danger")
        return redirect_url_for("home")

    if result == "still_confirmed":
        flash(_("Your account is already enabled."), "warning")
        return redirect_url_for("login_view")

    if result == "enabled":
        flash(
            _(
                "The validation process is over.\n"
                " You can now log in to begin to purchase."
            ),
            "success",
        )
        return redirect_url_for("login_view")

    flash(
        _(
            "The validation process failed because your account"
            " is disabled. Please ask your seller to fix"
            " the problem."
        ),
        "danger",
    )
    return redirect_url_for("home")


@app.route("/password_lost.html", methods=["GET", "POST"])
@requires_connection
def password_lost():
    # Check if the operation is possible
    if get_current_partner():
        return redirect_url_for("home")

    if len(request.form) == 0:
        return render_template("password_lost.html")

    email = request.form.get("login", False)
    if not email:
        flash(_("'Email' Field is required"), "danger")
        return render_template("password_lost.html")

    result = execute_odoo_command("res.partner", "eshop_password_lost", email)

    if result == "too_many_email":
        flash(
            _("There is a problem with your account." " Please contact your seller."),
            "danger",
        )
    elif result == "credential_maybe_sent":
        flash(
            _(
                " we sent an email to this mailbox, if this email was"
                " linked to an active account."
            ),
            "success",
        )
    return redirect_url_for("login_view", email=email)
