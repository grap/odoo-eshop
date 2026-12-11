def currency(value):
    if not value:
        value = 0
    return (f"{value:.2f}").replace(".", ",") + " €"
