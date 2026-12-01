from main_4 import Operation

class MultiData(Operation):
    def execute(self, structure):
        result = []
        for i in range(len(structure.data)):
            result.append(structure.data[i] * 2)
        structure.data = result