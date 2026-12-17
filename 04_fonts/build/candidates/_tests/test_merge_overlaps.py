# self-check for merge_overlaps() in tools/swf_font_inject.py.  Run: python3 -P 04_fonts/build/candidates/_tests/test_merge_overlaps.py
import importlib.util
spec = importlib.util.spec_from_file_location('sfi', 'tools/swf_font_inject.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
sq = lambda x, y, s: [(x, y), [(None, (x + s, y)), (None, (x + s, y + s)), (None, (x, y + s)), (None, (x, y))]]
r = m.merge_overlaps([sq(0, 0, 10), sq(5, 5, 10)], 0.5); assert len(r) == 1 and len(r[0][1]) == 8 and abs(m.area(r[0])) == 175, r
assert m.merge_overlaps([sq(0, 0, 10), m.reverse(sq(3, 3, 4))], 0.5) is None   # hole: untouched
assert m.merge_overlaps([sq(0, 0, 10), sq(20, 0, 5)], 0.5) is None             # disjoint: untouched
r = m.merge_overlaps([sq(0, 0, 10), sq(0, 5, 10)], 0.5); assert len(r) == 1 and abs(m.area(r[0])) == 150, r  # collinear side
r = m.merge_overlaps([sq(0, 0, 10), sq(2, 2, 3)], 0.5); assert len(r) == 1 and abs(m.area(r[0])) == 100, r   # contained
print('merge_overlaps self-check OK')
