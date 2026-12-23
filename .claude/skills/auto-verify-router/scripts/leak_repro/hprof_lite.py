#!/usr/bin/env python3
"""Minimal read-only HPROF (JAVA PROFILE 1.0.3, Android) parser for leak triage.

Usage (as module): h = Hprof(path); h.instances_of(classname); h.fields(obj_id)
"""
import struct, sys, collections

BASIC = {2: 'obj', 4: 'bool', 5: 'char', 6: 'float', 7: 'double', 8: 'byte', 9: 'short', 10: 'int', 11: 'long'}
SIZE = {4: 1, 5: 2, 6: 4, 7: 8, 8: 1, 9: 2, 10: 4, 11: 8}


class Hprof:
    def __init__(self, path):
        self.data = open(path, 'rb').read()
        d = self.data
        end = d.index(b'\0')
        self.idsize = struct.unpack('>I', d[end + 1:end + 5])[0]
        assert self.idsize == 4, self.idsize
        self.strings = {}
        self.class_name = {}          # class obj id -> name
        self.class_dump = {}          # class id -> (super, [(fname,type)], statics{name:(type,val)})
        self.inst = {}                # obj id -> (class id, offset, length)
        self.objarr = {}              # obj id -> (elem class id, [ids])
        self.primarr = {}             # obj id -> (type, offset, count)
        self.roots = collections.defaultdict(list)
        self.frame_roots = []
        self.thread_objs = {}
        self._parse(end + 1 + 4 + 8)
        self.name_to_class = collections.defaultdict(list)
        for cid, n in self.class_name.items():
            self.name_to_class[n].append(cid)

    def _id(self, o):
        return struct.unpack_from('>I', self.data, o)[0]

    def _parse(self, p):
        d = self.data
        n = len(d)
        while p < n:
            tag = d[p]; length = struct.unpack_from('>I', d, p + 5)[0]; body = p + 9
            if tag == 0x01:
                sid = self._id(body)
                self.strings[sid] = d[body + 4:body + length].decode('utf-8', 'replace')
            elif tag == 0x02:
                cid = self._id(body + 4); sid = self._id(body + 12)
                self.class_name[cid] = self.strings.get(sid, '?').replace('/', '.')
            elif tag in (0x0C, 0x1C):
                self._heap(body, body + length)
            p = body + length

    def _heap(self, p, end):
        d = self.data; I = self.idsize
        root_sizes = {0xFF: I, 0x01: 2 * I, 0x02: I + 8, 0x03: I + 8, 0x04: I + 4, 0x05: I, 0x06: I + 4,
                      0x07: I, 0x08: I + 8, 0x89: I, 0x8A: I, 0x8B: I, 0x8D: I, 0x8E: I + 8, 0x90: I, 0xC3: I}
        while p < end:
            t = d[p]; p += 1
            if t in root_sizes:
                self.roots[t].append(self._id(p))
                if t in (0x02, 0x03):   # JNI local / java frame: id, thread serial, frame
                    self.frame_roots.append((t, self._id(p), struct.unpack_from('>I', d, p + I)[0], struct.unpack_from('>i', d, p + I + 4)[0]))
                if t == 0x08:           # thread object: id, thread serial, stack serial
                    self.thread_objs[struct.unpack_from('>I', d, p + I)[0]] = self._id(p)
                p += root_sizes[t]
            elif t == 0xFE:  # heap dump info
                p += 4 + I
            elif t == 0x20:
                cid = self._id(p); sup = self._id(p + 8)
                q = p + 4 + 4 + 6 * I + 4
                cp = struct.unpack_from('>H', d, q)[0]; q += 2
                for _ in range(cp):
                    ty = d[q + 2]; q += 3 + (I if ty == 2 else SIZE[ty])
                ns = struct.unpack_from('>H', d, q)[0]; q += 2
                statics = {}
                for _ in range(ns):
                    sid = self._id(q); ty = d[q + I]; q += I + 1
                    sz = I if ty == 2 else SIZE[ty]
                    statics[self.strings.get(sid, '?')] = (ty, self._val(ty, q)); q += sz
                nf = struct.unpack_from('>H', d, q)[0]; q += 2
                fl = []
                for _ in range(nf):
                    fl.append((self.strings.get(self._id(q), '?'), d[q + I])); q += I + 1
                self.class_dump[cid] = (sup, fl, statics)
                p = q
            elif t == 0x21:
                oid = self._id(p); cid = self._id(p + 8); ln = struct.unpack_from('>I', d, p + 12)[0]
                self.inst[oid] = (cid, p + 16, ln); p += 16 + ln
            elif t == 0x22:
                oid = self._id(p); cnt = struct.unpack_from('>I', d, p + 8)[0]; ec = self._id(p + 12)
                self.objarr[oid] = (ec, [self._id(p + 16 + i * I) for i in range(cnt)]); p += 16 + cnt * I
            elif t == 0x23:
                oid = self._id(p); cnt = struct.unpack_from('>I', d, p + 8)[0]; ty = d[p + 12]
                self.primarr[oid] = (ty, p + 13, cnt); p += 13 + cnt * SIZE[ty]
            else:
                raise ValueError('unknown subtag 0x%x at %d' % (t, p - 1))

    def _val(self, ty, o):
        d = self.data
        if ty == 2: return self._id(o)
        fmt = {4: '>?', 5: '>H', 6: '>f', 7: '>d', 8: '>b', 9: '>h', 10: '>i', 11: '>q'}[ty]
        return struct.unpack_from(fmt, d, o)[0]

    def cls(self, oid):
        if oid in self.inst: return self.class_name.get(self.inst[oid][0], '?')
        if oid in self.objarr: return self.class_name.get(self.objarr[oid][0], '?') + '[]'
        if oid in self.primarr: return BASIC[self.primarr[oid][0]] + '[]'
        if oid in self.class_name: return 'class ' + self.class_name[oid]
        return None

    def fields(self, oid):
        """Ordered list of (declaring class, field, value) for an instance."""
        cid, off, ln = self.inst[oid]
        out = []; o = off; c = cid
        while c and c in self.class_dump:
            sup, fl, _ = self.class_dump[c]
            for name, ty in fl:
                out.append((self.class_name.get(c, '?'), name, ty, self._val(ty, o)))
                o += self.idsize if ty == 2 else SIZE[ty]
            c = sup
        return out

    def f(self, oid, name):
        for _, n, _, v in self.fields(oid):
            if n == name: return v
        raise KeyError(name)

    def instances_of(self, name):
        cids = set(self.name_to_class.get(name, []))
        return [o for o, (c, _, _) in self.inst.items() if c in cids]

    def string(self, oid):
        if not oid or oid not in self.inst: return None
        try:
            val = self.f(oid, 'value'); cnt = self.f(oid, 'count')
        except KeyError:
            return None
        if val not in self.primarr: return None
        ty, off, n = self.primarr[val]
        if ty == 8:  # compressed latin1
            return self.data[off:off + n].decode('latin1')
        return self.data[off:off + 2 * n].decode('utf-16-be', 'replace')

    def describe(self, oid, depth=0, maxdepth=0, indent='  '):
        c = self.cls(oid)
        lines = ['%s@%d %s' % (indent * depth, oid, c)]
        if oid in self.inst:
            for decl, n, ty, v in self.fields(oid):
                if ty == 2:
                    s = self.string(v) if self.cls(v) == 'java.lang.String' else None
                    lines.append('%s  %s = @%d %s%s' % (indent * depth, n, v, self.cls(v) if v else 'null',
                                                      (' "%s"' % s) if s is not None else ''))
                    if depth < maxdepth and v and v in self.inst:
                        lines += self.describe(v, depth + 1, maxdepth)
                else:
                    lines.append('%s  %s = %r' % (indent * depth, n, v))
        return lines


if __name__ == '__main__':
    h = Hprof(sys.argv[1])
    print('instances', len(h.inst), 'classes', len(h.class_dump))


def strong_paths(h, target, maxpaths=5):
    """BFS from GC roots to target over strong refs (skip java.lang.ref.Reference.referent)."""
    from collections import deque
    ref_classes = set()
    for cid, n in h.class_name.items():
        pass
    def is_ref_field(decl, name):
        return name == 'referent' and decl in ('java.lang.ref.Reference',)
    roots = []
    for t, ids in h.roots.items():
        if t in (0x89, 0x8A, 0x8B, 0x8D, 0x8E, 0x90):  # android-specific weak-ish roots
            continue
        roots += [(i, t) for i in ids]
    parent = {}
    q = deque()
    for r, t in roots:
        if r not in parent:
            parent[r] = (None, 'ROOT:0x%x' % t); q.append(r)
    found = []
    while q:
        o = q.popleft()
        if o == target:
            path = []; x = o
            while x is not None:
                p, lab = parent[x]; path.append((x, lab)); x = p
            return list(reversed(path))
        kids = []
        if o in h.inst:
            for decl, n, ty, v in h.fields(o):
                if ty == 2 and v and not is_ref_field(decl, n):
                    kids.append((v, n))
        elif o in h.objarr:
            for i, v in enumerate(h.objarr[o][1]):
                if v: kids.append((v, '[%d]' % i))
        elif o in h.class_dump:
            for n, (ty, v) in h.class_dump[o][2].items():
                if ty == 2 and v: kids.append((v, 'static ' + n))
        for v, lab in kids:
            if v not in parent and (v in h.inst or v in h.objarr or v in h.class_dump):
                parent[v] = (o, lab); q.append(v)
    return None
