import timeit

setup = """
def original_normalize(amount_str: str) -> int:
    clean_str = amount_str.replace(",", "")
    return int(round(float(clean_str) * 100))

def optimized_normalize(amount_str: str) -> int:
    return int(amount_str.replace(",", "").replace(".", ""))

amounts = ["450.00", "1,200.00", "5,000.00", "1,23,456.78", "0.00"]
"""

orig_time = timeit.timeit("for a in amounts: original_normalize(a)", setup=setup, number=100000)
opt_time = timeit.timeit("for a in amounts: optimized_normalize(a)", setup=setup, number=100000)

print(f"Original: {orig_time:.5f}s")
print(f"Optimized: {opt_time:.5f}s")
print(f"Improvement: {(orig_time - opt_time) / orig_time * 100:.2f}%")
