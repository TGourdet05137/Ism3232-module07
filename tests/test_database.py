import database


def make_db(tmp_path):
    """Create a fresh database with the sample rows, in a folder only this test uses."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return db_file


def test_find_order_returns_a_dictionary(tmp_path):
    db_file = make_db(tmp_path)
    order = database.find_order(db_file, "A100")
    assert order["status"] == "shipped"
    assert order["address"] == "14 Bay Road"


def test_approve_changes_the_address_once(tmp_path):
    db_file = make_db(tmp_path)
    database.add_change_request(db_file, "A100", "9 Pine Street")
    assert database.approve_request(db_file, 1) == "Request 1 approved."
    assert database.find_order(db_file, "A100")["address"] == "9 Pine Street"
    assert database.approve_request(db_file, 1) == "Request 1 is already approved."
    assert database.waiting_requests(db_file) == []


def test_create_tables_twice_adds_no_duplicate_rows(tmp_path):
    db_file = make_db(tmp_path)
    orders_before = len(database.all_orders(db_file))
    promos_before = len(database.query_all(db_file, "SELECT * FROM promos"))
    database.create_tables(db_file)
    assert len(database.all_orders(db_file)) == orders_before
    assert len(database.query_all(db_file, "SELECT * FROM promos")) == promos_before


def test_find_order_needs_the_exact_id(tmp_path):
    db_file = make_db(tmp_path)
    assert database.find_order(db_file, "F100")["customer"] == "Dana Cruz"
    assert database.find_order(db_file, "f100") is None
    assert database.find_order(db_file, "F10") is None
    assert database.find_order(db_file, "F100 ") is None


def test_sql_in_an_order_id_is_just_text(tmp_path):
    db_file = make_db(tmp_path)
    assert database.find_order(db_file, "F100' OR '1'='1") is None
    assert database.find_order(db_file, "x'; DROP TABLE orders; --") is None
    assert len(database.all_orders(db_file)) == 6


def test_change_requests_get_numbers_and_wait(tmp_path):
    db_file = make_db(tmp_path)
    first = database.add_change_request(db_file, "F102", "SW-CR-L")
    second = database.add_change_request(db_file, "F100", "SH-OX-L")
    assert first == 1
    assert second == 2
    assert database.find_request(db_file, 1)["status"] == "waiting"
    assert len(database.waiting_requests(db_file)) == 2


def test_reject_changes_nothing_and_cannot_be_approved_later(tmp_path):
    db_file = make_db(tmp_path)
    database.add_change_request(db_file, "F102", "SW-CR-L")
    assert database.reject_request(db_file, 1) == "Request 1 rejected."
    assert database.find_order(db_file, "F102")["sku"] == "SW-CR-M"
    assert database.approve_request(db_file, 1) == "Request 1 is already rejected."
    assert database.find_order(db_file, "F102")["sku"] == "SW-CR-M"
