# -*- coding: utf-8 -*-
import re

TOKEN_RE = re.compile(r"""
    \s*(?:
      (?P<eq>[=])              |
      (?P<op>[+\-−])           |
      (?P<mul>[×*])            |
      (?P<div>[/÷])            |
      (?P<pow>[\^½])           |
      (?P<sub>[_])             |
      (?P<lp>[(])  | (?P<rp>[)])   |
      (?P<lb>\[)  | (?P<rb>[\]]) |
      (?P<lc>[{])  | (?P<rc>[}])  |
      (?P<semi>[;]) | (?P<comma>[,]) |
      (?P<sum>[∑∏∫])           |
      (?P<bar>[|])             |
      (?P<num>\d+(?:\.\d+)?)   |
      (?P<let>[a-zA-Z])
    )
""", re.VERBOSE)


def tokenize(s):
    s = s.replace(" ", "")  # 删掉所有空格
    toks, pos = [], 0
    while pos < len(s):
        if s[pos:].strip() == '':
            break
        m = TOKEN_RE.match(s, pos)
        if not m or m.end() == pos:
            raise ValueError("无法解析字符 %r（位置 %d）" % (s[pos], pos))
        pos = m.end()
        toks.append((m.lastgroup, m.group(m.lastgroup)))
    return toks


def split_eq(s):
    parts, depth, cur = [], 0, ''
    in_bar = False
    for ch in s:
        if ch == '|':
            in_bar = not in_bar
        elif ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
            
        if ch == '=' and depth == 0 and not in_bar:
            parts.append(cur)
            cur = ''
        else:
            cur += ch
    parts.append(cur)
    return parts


class Parser:
    def __init__(self, toks):
        self.toks = toks
        self.i = 0
        # 在行列式 |...| 内部时，| 是闭口，不能当作隐式乘法的开头
        self.det_depth = 0

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else (None, None)

    def parse_seq(self, d=0):
        seq = [self.parse_expr(d)]
        while self.peek()[0] in ('semi', 'comma'):
            k, _ = self.toks[self.i]
            self.i += 1
            seq.append(('rest', d, 1.0 if k == 'semi' else 0.1))
            seq.append(self.parse_expr(d))
        return seq

    def parse_expr(self, d):
        node = self.parse_term(d)
        while self.peek()[0] == 'op':
            _, op = self.toks[self.i]
            self.i += 1
            node = ('bin', d, op, node, self.parse_term(d))
        return node

    def parse_term(self, d):
        node = self.parse_power(d)
        while True:
            k, _ = self.peek()
            if k in ('mul', 'div'):
                # A* 这类后缀星号（后面紧跟 = 、右括号或结尾）表示伴随符号，
                # 不是乘法，单独标记以便和 A 区分
                val = self.toks[self.i][1]
                nxt = self.toks[self.i + 1][0] if self.i + 1 < len(self.toks) else None
                if k == 'mul' and val == '*' and nxt in (None, 'eq', 'rp', 'rb', 'rc', 'semi', 'comma', 'bar'):
                    self.i += 1
                    node = ('star', d, node)
                    continue
                self.i += 1
                node = ('bin', d, '×' if k == 'mul' else '÷',
                        node, self.parse_power(d))
            elif (k in ('num', 'lp', 'lb', 'lc', 'sum', 'let')
                  or (k == 'bar' and self.det_depth == 0)):
                # 隐式乘法（行列式内部的 | 是闭口，除外）；2n、n(n+1) 均按乘法处理
                node = ('bin', d, '×', node, self.parse_power(d))
            else:
                return node

    def parse_power(self, d):
        node = self.parse_factor(d)
        while True:
            k, _ = self.peek()
            if k == 'pow':
                self.i += 1
                node = ('pow', d, node, self._parse_exponent(d))
            elif k == 'sub':
                self.i += 1
                node = ('sub', d, node, self._parse_script(d + 1))
            else:
                return node

    def _parse_exponent(self, d):
        k = self.peek()[0]
        if k in ('lp', 'lc'):
            save = self.i
            close = 'rp' if k == 'lp' else 'rc'
            self.i += 1
            e = self.parse_expr(d + 2)
            if self.peek()[0] == close:
                self.i += 1
                if (e[0] == 'bin' and e[2] == '÷'
                        and e[3][0] == 'num' and e[4][0] == 'num'):
                    return ('num', d + 1, e[3][2] / e[4][2])
                return e
            self.i = save
        return self.parse_factor(d + 1)

    def _parse_script(self, d):
        """上下标：() 按表达式解析；{} 按分组解析，支持 i=1、i,j 等组合"""
        if self.peek()[0] == 'lp':
            self.i += 1
            e = self.parse_expr(d)
            assert self.peek()[0] == 'rp', "括号不匹配"
            self.i += 1
            return e
        if self.peek()[0] == 'lc':
            self.i += 1
            items = [self.parse_expr(d)]
            while self.peek()[0] in ('eq', 'comma', 'semi'):
                self.i += 1
                items.append(self.parse_expr(d))
            assert self.peek()[0] == 'rc', "花括号不匹配"
            self.i += 1
            return items[0] if len(items) == 1 else ('seq', d, items)
        return self.parse_factor(d)

    def parse_factor(self, d):
        k, v = self.peek()
        if k == 'op':
            # 一元正负号：-(a-3) 中的负号不是两个数相减
            self.i += 1
            if v == '+':
                return self.parse_factor(d)
            return ('neg', d, self.parse_factor(d))
        if k == 'num':
            self.i += 1
            return ('num', d, float(v))
        if k == 'let':
            self.i += 1
            return ('var', d, v)
        if k == 'lp':
            self.i += 1
            node = self.parse_expr(d + 1)
            assert self.peek()[0] == 'rp', "括号不匹配"
            self.i += 1
            return node
        if k in ('lb', 'lc'):
            return self.parse_matrix(d, k)
        if k == 'sum':
            return self.parse_sum(d, v)
        if k == 'bar':
            self.i += 1
            self.det_depth += 1
            body = self.parse_expr(d)
            assert self.peek()[0] == 'bar', "竖线不配对"
            self.i += 1
            self.det_depth -= 1
            return ('det', d, body)
        if k == 'pow':
            self.i += 1
            return ('num', d + 1, 0.5)
        raise ValueError("意外的 token：%r" % (v,))

    def parse_matrix(self, d, bracket):
        self.i += 1
        close = 'rb' if bracket == 'lb' else 'rc'
        rows, row, col = [], [], 0
        while True:
            row.append(('elem', d, col, self.parse_expr(d)))
            col += 1
            k, _ = self.peek()
            if k == 'comma':
                self.i += 1
            elif k == 'semi':
                self.i += 1
                rows.append(row)
                row, col = [], 0
            elif k == close:
                self.i += 1
                rows.append(row)
                break
            else:
                raise ValueError("矩阵内意外的 token：%r" % (k,))
        return ('mat', d, '[' if bracket == 'lb' else '{', rows)

    def parse_sum(self, d, kind):
        self.i += 1
        sub = sup = None
        if self.peek()[0] == 'sub':
            self.i += 1
            sub = self._parse_script(d + 1)
        if self.peek()[0] == 'pow':
            self.i += 1
            sup = self._parse_script(d + 1)
        body = self.parse_power(d)
        return ('sum', d, kind, sub, sup, body)


def parse(s):
    parts = []
    for part in split_eq(s):
        p = Parser(tokenize(part))
        seq = p.parse_seq()
        assert p.i == len(p.toks), "解析不完整，剩余 %r" % (p.toks[p.i:],)
        parts.append(seq)
    return parts


def max_depth(tree):
    t = tree[0]
    if t in ('num', 'var', 'rest'):
        return tree[1]
    if t == 'elem':
        return max_depth(tree[3])
    if t == 'bin':
        return max(max_depth(tree[3]), max_depth(tree[4]))
    if t in ('pow', 'sub'):
        return max(max_depth(tree[2]), max_depth(tree[3]))
    if t == 'det':
        return max_depth(tree[2])
    if t == 'sum':
        ds = [max_depth(tree[5])]
        if tree[3]:
            ds.append(max_depth(tree[3]))
        if tree[4]:
            ds.append(max_depth(tree[4]))
        return max(ds)
    if t == 'mat':
        return max(max_depth(e) for row in tree[3] for e in row)
    if t == 'seq':
        return max(max_depth(n) for n in tree[2])
    return 0