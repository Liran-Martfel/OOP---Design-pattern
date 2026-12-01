class Context:
    def __init__(self):
        self.operation = None

    def set_operation(self, operation):
        self.operation = operation

    def run(self, structure):
        self.operation.execute(structure)