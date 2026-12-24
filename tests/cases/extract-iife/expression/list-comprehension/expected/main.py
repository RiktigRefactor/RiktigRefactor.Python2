def doubled(prices, rate):
    big = [price for price in prices if price > 1]
    return (lambda rate, big: [price * rate for price in big])(rate, big), big


assert doubled([1, 2, 3], 2) == ([4, 6], [2, 3])
