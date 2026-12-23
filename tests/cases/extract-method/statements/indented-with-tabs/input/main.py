def run(values):
	for value in values:
		# [
		double = value * 2
		values = values + [double]
		# ]
	return values


assert run([1, 2]) == [1, 2, 2, 4]
