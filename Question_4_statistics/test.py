from data_structure import Data_structure
from data_sort import Data_sort
from multi_data import MultiData
from context import Context


def print_stats(title, box):
    print(title, box.data)
    print("Size:", box.size())
    print("Average:", box.avg_amount())
    print("Positive:", box.positive_amount())
    print("Negative:", box.negative_amount())
    print()


box = Data_structure([5, -2, 8, 1, 0])
remote = Context()

print_stats("Start:", box)

remote.set_operation(Data_sort())
remote.run(box)
print_stats("After sort:", box)

remote.set_operation(MultiData())
remote.run(box)
print_stats("After x2:", box)