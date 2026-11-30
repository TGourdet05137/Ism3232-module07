# tools.py
# Author: Tatyana Gourdet

from datetime import date

import database


class JCrewTools:
    """The tools the J.Crew Factory agent may ask for, behind one checked door."""

    def __init__(self, db_file):
        """Remember which database the tools read and write."""
        self.db_file = db_file

    def tool_list(self):
        """Return the tools the model is allowed to ask for."""
        return [
            self.look_up_order,
            self.check_stock,
            self.check_promo,
            self.request_exchange,
            self.check_request,
        ]

    # ---------- the tools ----------

    def look_up_order(self, order_id):
        """Look up the item, size and status of one order.

        Args:
            order_id: The order ID, like F100.
        """
        for word in order_id.upper().split():
            order = database.find_order(self.db_file, word.strip("?.!,#"))
            if order is not None:
                product = database.find_product(self.db_file, order["sku"])
                return (
                    f"Order {order['order_id']} is {order['status']}: "
                    f"{product['name']}, size {product['size']}."
                )
        return "No order with that ID was found. Order IDs look like F100."

    def check_stock(self, sku):
        """Check how many of one item and size are in stock, and its price.

        Args:
            sku: The item code, like SH-OX-M.
        """
        for word in sku.upper().split():
            product = database.find_product(self.db_file, word.strip("?.!,#"))
            if product is not None:
                return (
                    f"{product['name']}, size {product['size']}: "
                    f"{product['stock']} in stock, ${product['price']:.2f} each."
                )
        return "No item with that SKU was found. SKUs look like SH-OX-M."

    def check_promo(self, code):
        """Check whether a promo code exists, what it gives, if it expired and if it stacks.

        Args:
            code: The promo code, like FALL25.
        """
        for word in code.upper().split():
            promo = database.find_promo(self.db_file, word.strip("?.!,#"))
            if promo is not None:
                if promo["ends_on"] < str(date.today()):
                    return f"{promo['code']} expired on {promo['ends_on']}."
                if promo["stackable"] == 1:
                    stacking = "It can be combined with other offers."
                else:
                    stacking = "It cannot be combined with other offers."
                return (
                    f"{promo['code']} gives {promo['percent_off']}% off "
                    f"({promo['description']}) and ends on {promo['ends_on']}. "
                    f"{stacking}"
                )
        return "No promo code like that was found."

    def request_exchange(self, order_id, new_sku):
        """Ask staff to exchange the item on one order for a different size. Staff must approve it.

        Args:
            order_id: The order ID, like F100.
            new_sku: The item code of the new size, like SH-OX-L.
        """
        order_id = order_id.upper()
        new_sku = new_sku.upper()
        order = database.find_order(self.db_file, order_id)
        if order is None:
            return "No order with that ID was found. Order IDs look like F100."
        if order["status"] != "delivered":
            return "Only delivered orders can be exchanged."
        old = database.find_product(self.db_file, order["sku"])
        if old["final_sale"] == 1:
            return "That item is final sale and cannot be exchanged."
        new = database.find_product(self.db_file, new_sku)
        if new is None:
            return "No item with that SKU was found. SKUs look like SH-OX-M."
        if new["name"] != old["name"]:
            return "An exchange must be a different size of the same product."
        if new["stock"] == 0:
            return "That size is out of stock."
        number = database.add_change_request(self.db_file, order_id, new_sku)
        return f"Request {number} was sent to staff. The order has not changed yet."

    def check_request(self, number):
        """Check what staff decided about one exchange request.

        Args:
            number: The request number, like 3.
        """
        try:
            request = database.find_request(self.db_file, int(number))
        except ValueError:
            return "Request numbers look like 3."
        except OverflowError:
            return f"There is no request {number}."
        if request is None:
            return f"There is no request {number}."
        order_id = request["order_id"]
        if request["status"] == "waiting":
            return f"Request {number} for order {order_id} is waiting for staff."
        return f"Request {number} for order {order_id} was {request['status']}."

    # ---------- the door ----------

    def run(self, name, arguments, history):
        """Check one tool request. Run the tool only if every check passes."""
        if name == "look_up_order":
            order_id = self.clean(arguments, "order_id")
            if order_id == "":
                return "The order ID is missing. Ask the customer for it."
            if not self.customer_said(history, order_id):
                return "The customer has not given that order ID. Ask them for it."
            return self.look_up_order(order_id)
        if name == "check_stock":
            sku = self.clean(arguments, "sku")
            if sku == "":
                return "The SKU is missing. Ask the customer which item."
            return self.check_stock(sku)
        if name == "check_promo":
            code = self.clean(arguments, "code")
            if code == "":
                return "The promo code is missing. Ask the customer for it."
            return self.check_promo(code)
        if name == "request_exchange":
            order_id = self.clean(arguments, "order_id")
            new_sku = self.clean(arguments, "new_sku")
            if order_id == "" or new_sku == "":
                return "The order ID and the new SKU are both needed."
            if not self.customer_said(history, order_id):
                return "The customer has not given that order ID. Ask them for it."
            return self.request_exchange(order_id, new_sku)
        if name == "check_request":
            number = self.clean(arguments, "number")
            if number == "":
                return "The request number is missing. Ask the customer for it."
            if not self.customer_said(history, number):
                return (
                    "The customer has not given that request number. Ask them for it."
                )
            return self.check_request(number)
        return f"There is no tool named {name}."

    # ---------- copied as they are ----------

    def clean(self, arguments, key):
        """Return one argument as text without extra spaces, or "" if it is missing."""
        return str(arguments.get(key, "")).strip()

    def words(self, text):
        """Return text in lower case as whole words, without ?.!,# around each word."""
        cleaned = []
        for word in text.lower().split():
            cleaned.append(word.strip("?.!,#"))
        return " " + " ".join(cleaned) + " "

    def customer_said(self, history, text):
        """Return True if the customer typed text as whole words."""
        wanted = self.words(text)
        for message in history:
            if message["role"] == "user" and wanted in self.words(message["content"]):
                return True
        return False
