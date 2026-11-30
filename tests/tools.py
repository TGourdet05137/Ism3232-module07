import database
from tools import JCrewTools


def make_tools(tmp_path):
    """Build tools over a fresh database with the sample rows."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return JCrewTools(db_file)


def customer(text):
    """Build a history that holds one customer message."""
    return [{"role": "user", "content": text}]


def test_look_up_order_finds_an_order_the_customer_typed(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("Has F100 been delivered?")
    result = tools.run("look_up_order", {"order_id": "F100"}, history)
    assert "Order F100 is delivered" in result
    assert "oxford shirt" in result


def test_look_up_order_finds_the_id_in_a_whole_sentence(tmp_path):
    tools = make_tools(tmp_path)
    result = tools.look_up_order("where is f101?")
    assert "Order F101 is shipped" in result


def test_an_order_id_the_customer_never_typed_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("Hello, where is my package?")
    result = tools.run("look_up_order", {"order_id": "F100"}, history)
    assert "has not given that order ID" in result


def test_a_typo_order_id_does_not_count_as_typed(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("Exchange order F1000 for SH-OX-L")
    lookup = tools.run("look_up_order", {"order_id": "F100"}, history)
    exchange = {"order_id": "F100", "new_sku": "SH-OX-L"}
    filed = tools.run("request_exchange", exchange, history)
    assert "has not given that order ID" in lookup
    assert "has not given that order ID" in filed
    assert database.waiting_requests(tools.db_file) == []


def test_check_stock_reports_stock_and_price(tmp_path):
    tools = make_tools(tmp_path)
    result = tools.run("check_stock", {"sku": "SH-OX-M"}, [])
    assert "12 in stock" in result
    assert "$39.50" in result


def test_check_stock_with_an_unknown_sku(tmp_path):
    tools = make_tools(tmp_path)
    result = tools.run("check_stock", {"sku": "ZZ-ZZ-Z"}, [])
    assert "No item with that SKU" in result


def test_check_promo_says_an_old_code_expired(tmp_path):
    tools = make_tools(tmp_path)
    result = tools.run("check_promo", {"code": "SUMMER30"}, [])
    assert "expired on 2026-08-31" in result


def test_check_promo_gives_the_offer_and_whether_it_stacks(tmp_path):
    tools = make_tools(tmp_path)
    # WELCOME10 ends 2027-03-31. After that date, pick a code that has not ended.
    result = tools.run("check_promo", {"code": "WELCOME10"}, [])
    assert "10% off" in result
    assert "can be combined" in result


def test_check_promo_with_an_unknown_code(tmp_path):
    tools = make_tools(tmp_path)
    result = tools.run("check_promo", {"code": "FREE50"}, [])
    assert "No promo code" in result


def test_exchange_files_a_request_and_leaves_the_order_alone(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("I need a larger size for order F102")
    exchange = {"order_id": "F102", "new_sku": "SW-CR-L"}
    result = tools.run("request_exchange", exchange, history)
    assert "has not changed yet" in result
    assert len(database.waiting_requests(tools.db_file)) == 1
    assert database.find_order(tools.db_file, "F102")["sku"] == "SW-CR-M"


def test_exchange_is_refused_for_a_final_sale_item(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("Can I exchange the blazer on order F103 for a small?")
    exchange = {"order_id": "F103", "new_sku": "BL-NV-S"}
    result = tools.run("request_exchange", exchange, history)
    assert "final sale" in result
    assert database.waiting_requests(tools.db_file) == []


def test_exchange_is_refused_before_the_order_is_delivered(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("Exchange order F104 for a medium")
    exchange = {"order_id": "F104", "new_sku": "SH-OX-M"}
    result = tools.run("request_exchange", exchange, history)
    assert "Only delivered orders" in result
    assert database.waiting_requests(tools.db_file) == []


def test_exchange_is_refused_for_a_different_product(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("Exchange order F100 for the sweater")
    exchange = {"order_id": "F100", "new_sku": "SW-CR-L"}
    result = tools.run("request_exchange", exchange, history)
    assert "different size of the same product" in result
    assert database.waiting_requests(tools.db_file) == []


def test_exchange_is_refused_when_the_new_size_is_out_of_stock(tmp_path):
    tools = make_tools(tmp_path)
    sql = "UPDATE products SET stock = 0 WHERE sku = ?"
    database.change(tools.db_file, sql, ("SH-OX-L",))
    history = customer("Exchange order F100 for a large")
    exchange = {"order_id": "F100", "new_sku": "SH-OX-L"}
    result = tools.run("request_exchange", exchange, history)
    assert "out of stock" in result
    assert database.waiting_requests(tools.db_file) == []


def test_check_request_reports_what_staff_decided(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("I need a larger size for order F102")
    exchange = {"order_id": "F102", "new_sku": "SW-CR-L"}
    tools.run("request_exchange", exchange, history)
    ask = customer("What happened to request 1?")
    assert "is waiting for staff" in tools.run("check_request", {"number": "1"}, ask)
    database.reject_request(tools.db_file, 1)
    assert "was rejected" in tools.run("check_request", {"number": "1"}, ask)


def test_missing_arguments_and_unknown_tools(tmp_path):
    tools = make_tools(tmp_path)
    assert "missing" in tools.run("look_up_order", {}, [])
    assert "both needed" in tools.run("request_exchange", {}, [])
    assert "There is no tool named fly" in tools.run("fly", {}, [])
