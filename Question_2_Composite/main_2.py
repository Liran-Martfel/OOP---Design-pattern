class leaf:
    def __init__(self, value):
        self.value = value

    def Sum(self):
        return self.value

    def zugi(self):
        if self.value % 2 == 0:
            return True
        else:
            return False


class branch:
    def __init__(self, value):
        self.value = value
        self.children = []

    def add(self, child):
        self.children.append(child)

    def Sum(self):
        total = self.value
        to_visit = list(self.children)
        while len(to_visit) > 0:
            current = to_visit.pop()
            total = total + current.value
            if isinstance(current, branch):
                to_visit.extend(current.children)
        return total

    def zugi(self):
        for child in self.children:
            if not child.zugi():
                return False
        return True


root = branch(10)
b3 = branch(3)
b2 = branch(2)

b3.add(leaf(1))
b3.add(leaf(4))
b2.add(leaf(6))

root.add(b3)
root.add(leaf(7))
root.add(b2)

print(root.Sum())
print(root.zugi())

root2 = branch(5)
root2.add(leaf(2))
root2.add(leaf(8))
print(root2.zugi())