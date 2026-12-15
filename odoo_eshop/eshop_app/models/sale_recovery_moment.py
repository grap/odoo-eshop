from ..models.models import (
    execute_odoo_command,
)
from .res_partner import get_current_partner_id


def get_activer_recovery_moments():
    #  Get Recovery moment with no limitation
    #       + the ones with limitation where the partner is
    #
    # Search method (instead of browse_by_search) avoid to browse
    # every fields that needs more user access or can be linked
    # to other module and complexity
    # Side effect : load object on view and add inherit models with eshop_mixin
    partner_id = get_current_partner_id()
    if partner_id:
        domain = [
            "&",
            "|",
            ("limited_partners_ids", "in", partner_id),
            ("is_limited", "=", False),
            ("state", "=", "pending_sale"),
        ]
    else:
        domain = [
            "&",
            "|",
            ("limited_partners_ids", "=", False),
            ("is_limited", "=", False),
            ("state", "=", "pending_sale"),
        ]
    return execute_odoo_command(
        "sale.recovery.moment",
        "search",
        domain,
        order="min_recovery_date",
    )
