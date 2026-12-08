def item_total(price, count):
    return price * count

def checkout(cart):
    total = 0
    for item, price, count in cart:
        total += price * count
    if total >= 30000:
        return int(total * 0.9)
    return total
