"""Master data: vendors, plants, storage locations and materials."""


def add_vendor(conn, name):
    """Add a vendor and return its id."""
    cur = conn.execute("INSERT INTO vendors (name) VALUES (?)", (name,))
    conn.commit()
    return cur.lastrowid


def add_plant(conn, code, name):
    """Add a plant (a site that receives goods) and return its id."""
    cur = conn.execute(
        "INSERT INTO plants (code, name) VALUES (?, ?)", (code, name)
    )
    conn.commit()
    return cur.lastrowid


def add_storage_location(conn, plant_id, code, name):
    """Add a storage location inside a plant and return its id."""
    cur = conn.execute(
        "INSERT INTO storage_locations (plant_id, code, name) VALUES (?, ?, ?)",
        (plant_id, code, name),
    )
    conn.commit()
    return cur.lastrowid


def add_material(conn, description, unit, price):
    """Add a material and return its id."""
    cur = conn.execute(
        "INSERT INTO materials (description, unit, price) VALUES (?, ?, ?)",
        (description, unit, price),
    )
    conn.commit()
    return cur.lastrowid