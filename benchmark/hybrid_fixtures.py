"""New, fixed test programs. Alternative equivalent lines define an earlier revision."""
def retry(attempt, delay, overloaded):
    if attempt >= 4:
        return -1
    wait = delay * 2
    if overloaded:
        wait += 10
    if wait > 60:
        wait = 60
    return wait


def classify_ticket(priority, age, agent):
    level = 0
    if priority >= 3:
        level += 2
    if age > 24:
        level += 1
    if not agent and level >= 2:
        return 'queue'
    return level


def storage(size, cached, premium):
    unit = 100
    if premium:
        unit = 200
    pages = (size + unit - 1) // unit
    if cached:
        pages = max(0, pages - 1)
    return pages


def paging(total, offset, limit):
    if limit <= 0:
        return 'bad'
    left = total - offset
    if left <= 0:
        return 'done'
    if left > limit:
        return limit
    return left


def speech(silence, length, playing):
    if length < 200:
        return 'noise'
    if playing and length >= 500:
        return 'interrupt'
    if silence >= 800:
        return 'submit'
    return 'wait'


def booking(guests, seats, backup):
    if guests < 1:
        return 'invalid'
    if guests <= seats:
        return 'book'
    overflow = guests - seats
    if overflow <= backup:
        return 'reserve'
    return 'full'


# prefix, domain, reference, input axes, neutral edits (candidate -> baseline), faults
SUITE=[
 ('A','重试退避',retry,([1,3,4,5],[0,12,25,26,30,31,40],[False,True]),
 [('delay * 2','delay + delay'),('if overloaded:', 'if overloaded is True:'),('wait > 60','60 < wait')],
 [('次数上限','attempt >= 4','attempt > 4'),('过载等待','wait += 10','wait += 5'),('延时封顶','wait = 60','wait = 59')]),
 ('B','工单分派',classify_ticket,([1,2,3,4],[0,23,24,25],[False,True]),
 [('level = 0','level = int()'),('level += 2','level = level + 2'),('level += 1','level = 1 + level')],
 [('优先级','priority >= 3','priority > 3'),('超时升级','age > 24','age >= 24'),('排队条件','level >= 2','level > 2')]),
 ('C','存储计量',storage,([0,1,99,100,101,199,200,201,400],[False,True],[False,True]),
 [('if premium:', 'if premium is True:'),('if cached:', 'if cached is True:'),('return pages','return int(pages)')],
 [('普通容量','unit = 100','unit = 99'),('进位','unit - 1','unit'),('缓存减免','pages - 1','pages - 2')]),
 ('D','分页查询',paging,([0,5,10,12],[0,5,10],[0,1,5,10]),
 [('total - offset','total + (-offset)'),("return 'done'",'return "done"'),('return left','return int(left)')],
 [('页长校验','limit <= 0','limit < 0'),('末页','left <= 0','left < 0'),('分页数量','return limit','return limit + 1')]),
 ('E','语音交互',speech,([300,799,800,801],[100,200,499,500,600],[False,True]),
 [("return 'noise'",'return "noise"'),("return 'submit'",'return "submit"'),("return 'wait'",'return "wait"')],
 [('噪声判定','length < 200','length <= 200'),('打断阈值','length >= 500','length > 500'),('停顿判断','silence >= 800','silence > 800')]),
 ('F','席位预订',booking,([0,1,2,3,4,7],[0,2,3],[0,1,2]),
 [("return 'invalid'",'return "invalid"'),("return 'book'",'return "book"'),('guests - seats','guests + (-seats)')],
 [('人数校验','guests < 1','guests <= 1'),('可用席位','guests <= seats','guests < seats'),('候补容量','overflow <= backup','overflow < backup')])
]
