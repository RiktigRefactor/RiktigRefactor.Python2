def moved(value, values):
	double = value * 2
	values = values + [double]
	return double, values

def run(values):
	for value in values:
		double, values = moved(value, values)
	return values


assert run([1, 2]) == [1, 2, 2, 4]
