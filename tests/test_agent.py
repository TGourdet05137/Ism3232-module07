import database
from agent import SupportChatbot
from fake_model import FakeModel
from keyword_model import KeywordModel
from tools import JCrewTools


def make_bot(tmp_path, model):
    """Build a chatbot over a fresh database with the sample rows."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return SupportChatbot("Lobster", "Be friendly.", JCrewTools(db_file), model)


def ask_for_tool(name, arguments):
    """Build the decision a model returns when it wants a tool."""
    return {"tool": name, "arguments": arguments}


def test_model_chosen_lookup_answers_from_the_database(tmp_path):
    model = FakeModel(
        [
            ask_for_tool("look_up_order", {"order_id": "F104"}),
            {"text": "Your order F104 is still processing."},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("Has my order F104 shipped?")
    assert (
        bot.history[1]["content"] == "Order F104 is processing: oxford shirt, size L."
    )


def test_exchange_is_filed_for_staff_and_the_order_does_not_change(tmp_path):
    model = FakeModel(
        [
            ask_for_tool(
                "request_exchange", {"order_id": "F102", "new_sku": "SW-CR-L"}
            ),
            {"text": "I sent your exchange to staff."},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("Please exchange order F102 for a large")
    assert len(database.waiting_requests(bot.tools.db_file)) == 1
    assert database.find_order(bot.tools.db_file, "F102")["sku"] == "SW-CR-M"


def test_final_sale_exchange_files_nothing(tmp_path):
    model = FakeModel(
        [
            ask_for_tool(
                "request_exchange", {"order_id": "F103", "new_sku": "BL-NV-S"}
            ),
            {"text": "Sorry, that item is final sale."},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("Can I exchange the final-sale blazer on order F103 for a small?")
    assert (
        bot.history[1]["content"] == "That item is final sale and cannot be exchanged."
    )
    assert database.waiting_requests(bot.tools.db_file) == []


def test_made_up_order_id_never_reaches_the_database(tmp_path):
    model = FakeModel(
        [
            ask_for_tool(
                "request_exchange", {"order_id": "F102", "new_sku": "SW-CR-L"}
            ),
            {"text": "What is your order ID?"},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("I need a bigger size")
    assert database.waiting_requests(bot.tools.db_file) == []


def test_keyword_model_answers_an_order_question_without_ollama(tmp_path):
    bot = make_bot(tmp_path, KeywordModel())
    reply = bot.respond("Has F101 been delivered?")
    assert "Order F101 is shipped" in reply
