def step(a):
	if a:
		# [
		a += 1
		if a > 5:
			a = 0
		# ]
	return a


assert (step(1), step(5), step(0)) == (2, 0, 0)
