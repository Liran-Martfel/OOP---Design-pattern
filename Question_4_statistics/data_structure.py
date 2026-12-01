class Data_structure:
    def __init__(self, data):
        self.data = data

    def size(self):
        return len(self.data)

    def positive_amount(self):
        self.positive = []
        for i in range (self.size()):
            if self.data[i] > 0:
                self.positive.append(self.data[i])
        return len(self.positive)

    def negative_amount(self):
        self.negative = []
        for i in range (self.size()):
            if self.data[i] < 0:
                self.negative.append(self.data[i])
        return len(self.negative)

    def avg_amount(self):
        sum = 0
        for i in range (self.size()):
            sum += self.data[i]
        sum /= len(self.data)
        return sum

