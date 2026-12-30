"""Fixed boundary study. The first parameter is swept either side of the threshold."""

def cache(age, pinned):
    if pinned:
        return 'keep'
    if age >= 30:
        return 'refresh'
    return 'reuse'


def parcel(weight, express):
    price = 10
    if weight >= 20:
        price += 8
    if express:
        price += 12
    return price


def queue_depth(size, paused):
    if paused:
        return 'halt'
    result = 'accept'
    if size >= 50:
        result = 'defer'
    return result


def battery(level, plugged):
    if level >= 40:
        return 'normal'
    if plugged:
        return 'charge'
    return 'save'


def warehouse(stock, pending):
    if stock >= 15:
        return 'ready'
    status = 'restock'
    if pending:
        status = 'wait'
    return status


def course(score, bonus):
    points = 0
    if bonus:
        points += 1
    if score >= 60:
        points += 2
    return points


def image(width, preview):
    if preview:
        return 'preview'
    if width >= 800:
        return 'scale'
    return 'copy'


def notifications(count, quiet):
    group = False
    if count >= 10:
        group = True
    if quiet:
        return 'hide'
    return group


# Behavior-preserving rewrites, applied to the earlier version only.
SUITE = [
 ('C','缓存刷新',cache,30,[('if pinned:', 'if pinned is True:'),("return 'reuse'",'return "reuse"')]),
 ('P','包裹计价',parcel,20,[('price = 10','price = 5 + 5'),('if express:', 'if express is True:')]),
 ('Q','队列调度',queue_depth,50,[('if paused:', 'if paused is True:'),("result = 'defer'",'result = "defer"')]),
 ('B','电池模式',battery,40,[("return 'normal'",'return "normal"'),('if plugged:', 'if plugged is True:')]),
 ('W','库存状态',warehouse,15,[("return 'ready'",'return "ready"'),('if pending:', 'if pending is True:')]),
 ('S','课程积分',course,60,[('if bonus:', 'if bonus is True:'),('points += 2','points = points + 2')]),
 ('I','图像缩放',image,800,[("return 'scale'",'return "scale"'),("return 'copy'",'return "copy"')]),
 ('N','通知合并',notifications,10,[('group = True','group = bool(1)'),('if quiet:', 'if quiet is True:')])
]
