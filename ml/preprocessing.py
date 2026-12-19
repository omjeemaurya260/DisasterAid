SEVERITY_MAP = {"Low": 1, "Moderate": 2, "High": 3, "Critical": 4}
CATEGORY_MAP = {
    "Food": 1,
    "Drinking Water": 2,
    "Medicines": 3,
    "Blankets": 4,
    "Clothing": 5,
    "Emergency Kits": 6,
}


def feature_row(category, population, historical_consumption, previous_demand, severity, days):
    return [
        CATEGORY_MAP.get(category, 0),
        max(float(population or 0), 0),
        max(float(historical_consumption or 0), 0),
        max(float(previous_demand or 0), 0),
        SEVERITY_MAP.get(severity, 1),
        max(int(days or 0), 0),
    ]
