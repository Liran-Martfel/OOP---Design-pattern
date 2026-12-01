from main_4 import Operation

class Data_sort(Operation):
    def execute(self, structure):
        structure.data = sorted(structure.data)