# tools.py
# Author: TATYANA GOURDET

import database


class JCrewTools:
    """The tools the J.Crew Factory agent may ask for, behind one checked door."""

    def __init__(self, db_file):
        """Remember which database the tools read and write."""
        self.db_file = db_file

    def tool_list(self):
        """Return the tools the model is allowed to ask for."""
        # Copy this from your Week 12 Toolbox and add the new tools.
        return [
            self.look_up_order,
            self.check_stock,
            self.request_address_change,
            self.request_exchange,
            self.check_request,
        ]

    def look_up_order(self, order_id):
        """Look up the status of one order.

        Args:
            order_id: The order ID, like A100.
        """
        for word in order_id.upper().split():
            order = database.find_order(self.db_file, word.strip("?.!,#"))
            if order is not None:
                product = database.find_product(self.db_file, order["sku"])
                return (
                    f"Order {order['order_id']} is {order['status']}: "
                    f"{product['name']}, size {product['size']}."
                )
        return "No order with that ID was found. Order IDs look like A100."

    def check_stock(self, item):
        """Check how many of one product are in stock.

        Args:
            item: The product name, like day pack.
        """
        wanted = self.words(item)
        for name in database.product_names(self.db_file):
            if self.words(name) in wanted:
                product = database.find_product(self.db_file, name)
                return f"We have {product['stock']} {product['name']} in stock."
        return "No product with that name was found."

    def request_address_change(self, order_id, new_address):
        """Ask staff to change the shipping address on one order. Staff must approve it.

        Args:
            order_id: The order ID, like A100.
            new_address: The full new shipping address.
        """
        order_id = order_id.upper()
        if database.find_order(self.db_file, order_id) is None:
            return "No order with that ID was found. Order IDs look like A100."
        number = database.add_change_request(self.db_file, order_id, new_address)
        return f"Request {number} was sent to staff. The address has not changed yet."

    def request_exchange(self, order_id, new_sku):
        """Ask staff to exchange an eligible order item. Staff must approve it."""
        order = database.find_order(self.db_file, order_id.upper())
        if order is None:
            return "No order with that ID was found. Order IDs look like F100."
        old_product = database.find_product(self.db_file, order["sku"])
        if old_product["final_sale"]:
            return "That item is final sale and cannot be exchanged."
        new_product = database.find_product(self.db_file, new_sku.upper())
        if new_product is None:
            return "No product with that SKU was found."
        if new_product["stock"] < 1:
            return "That item is out of stock and cannot be exchanged."
        number = database.add_change_request(
            self.db_file, order_id.upper(), new_sku.upper()
        )
        return f"Request {number} was sent to staff. The order has not changed yet."

    def check_request(self, number):
        """Check what staff decided about one address change request.

        Args:
            number: The request number, like 1.
        """
        for word in number.split():
            request = database.find_request(self.db_file, word.strip("?.!,#"))
            if request is not None:
                return f"Request {request['number']} is {request['status']}."
        return "No request with that number was found."

    def clean(self, arguments, key):
        """Return one argument as text without extra spaces, or "" if missing."""
        return str(arguments.get(key, "")).strip()

    def words(self, text):
        """Normalize text into whole words, ignoring common punctuation."""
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
            item = self.clean(arguments, "item")
            if item == "":
                return "The product is missing. Ask the customer which product."
            return self.check_stock(item)
        if name == "request_address_change":
            order_id = self.clean(arguments, "order_id")
            new_address = self.clean(arguments, "new_address")
            if order_id == "" or new_address == "":
                return "The order ID and the new address are both needed."
            if not self.customer_said(history, order_id):
                return "The customer has not given that order ID. Ask them for it."
            if not self.customer_said(history, new_address):
                return "The customer has not given that address. Ask them for it."
            return self.request_address_change(order_id, new_address)
        if name == "request_exchange":
            order_id = self.clean(arguments, "order_id")
            new_sku = self.clean(arguments, "new_sku")
            if order_id == "" or new_sku == "":
                return "The order ID and the new product SKU are both needed."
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
