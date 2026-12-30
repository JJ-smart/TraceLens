"""Six small deterministic fixtures. Amounts are integer cents."""
from itertools import product


def shipping(amount, member, remote):
    fee = 800
    if member:
        fee = 400
    if amount >= 9900:
        fee = 0
    if remote:
        fee += 300
    return fee


def schedule(start, end, busy_start, busy_end):
    if end <= start:
        return 'invalid'
    if start >= busy_end:
        return 'free'
    if end <= busy_start:
        return 'free'
    return 'busy'


def retrieve(score, rerank, has_source):
    if not has_source:
        return 'no evidence'
    if score >= 75:
        return 'answer'
    if score < 60:
        return 'reject'
    if rerank >= 85:
        return 'answer'
    return 'reject'


def quota(tokens, quota_left, vip):
    limit = 256
    if vip:
        limit = 512
    if tokens > limit:
        return 'split'
    if tokens > quota_left:
        return 'wait'
    return 'send'


def invoice(price, count, coupon):
    subtotal = price * count
    if count >= 3:
        subtotal = subtotal * 9 // 10
    if coupon and subtotal >= 5000:
        subtotal -= 500
    return subtotal


def search(query, online, cached):
    term = query.strip()
    if not term:
        return 'empty'
    if cached:
        return 'cache'
    if online:
        return 'network'
    return 'unavailable'


# Each substitution is unique within its reference function. IDs remain stable.
FIXTURES = [
 ('S','运费计算',shipping,([4999,9899,9900,9901,15000],[False,True],[False,True]),[
 ('免邮边界','amount >= 9900','amount > 9900'),
 ('会员费率','fee = 400','fee = 500'),
 ('偏远附加费','fee += 300','fee += 200'),
 ('默认运费','fee = 800','fee = 600')]),
 ('T','教室时段',schedule,([8,9,10,11,12],[9,10,11,12],[9,10],[11,12]),[
 ('空区间','end <= start','end < start'),
 ('结束边界','start >= busy_end','start > busy_end'),
 ('开始边界','end <= busy_start','end < busy_start'),
 ('冲突判定',"return 'busy'","return 'free'")]),
 ('R','检索放行',retrieve,([59,60,65,74,75,76],[60,84,85,86],[False,True]),[
 ('忽略证据','if not has_source:', 'if False:'),
 ('高分边界','score >= 75','score > 75'),
 ('低分边界','score < 60','score <= 60'),
 ('重排阈值','rerank >= 85','rerank > 85')]),
 ('Q','请求配额',quota,([100,255,256,257,510,512,513],[100,256,512],[False,True]),[
 ('默认额度','limit = 256','limit = 255'),
 ('会员额度','limit = 512','limit = 511'),
 ('分片条件','tokens > limit','tokens >= limit'),
 ('剩余额度','tokens > quota_left','tokens >= quota_left')]),
 ('I','订单折扣',invoice,([999,1250,2000,2500,5000],[1,2,3,4],[False,True]),[
 ('件数边界','count >= 3','count > 3'),
 ('折扣比例','* 9 // 10','* 8 // 10'),
 ('满减门槛','subtotal >= 5000','subtotal > 5000'),
 ('优惠券金额','subtotal -= 500','subtotal -= 600')]),
 ('F','搜索路由',search,(['','  ','abc',' x '],[False,True],[False,True]),[
 ('空白字符','query.strip()','query'),
 ('缓存条件','if cached:', 'if cached and online:'),
 ('联网条件','if online:', 'if not online:'),
 ('不可用状态',"return 'unavailable'","return 'empty'")])
]
