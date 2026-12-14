import unittest
from guard_preflight import candidate, build_index, effects

class GuardTest(unittest.TestCase):
 def test_unflagged_or_missing_source(self):
  self.assertEqual(candidate('',2,100,True),set())
  self.assertEqual(candidate('LENGTH_OUTLIER',None,100,True),{'length_flag'})
 def test_singleton_off_domain_is_not_lost(self):
  self.assertEqual(candidate('LENGTH_OUTLIER',2,1,True),{'length_flag','short_source','short_and_technical'})
 def test_repeated_but_not_technical(self):
  self.assertEqual(candidate('UNCHANGED,LENGTH_OUTLIER',2,5,False),{'length_flag','short_source','short_and_repeated'})
 def test_long_technical_is_outside_incident_rule(self):
  self.assertEqual(candidate('LENGTH_OUTLIER',3,20,True),{'length_flag'})
 def test_sense_and_entry_coverage_not_conflated(self):
  ix=build_index([(1,10,20),(2,11,20),(3,12,21),(4,12,21)])
  self.assertEqual(effects(ix,{1,3}),dict(senses=2,entries=2,senses_losing_last_italian_gloss=1,entries_losing_last_italian_gloss=0))
  self.assertEqual(effects(ix,{3,4}),dict(senses=1,entries=1,senses_losing_last_italian_gloss=1,entries_losing_last_italian_gloss=1))

if __name__=='__main__':unittest.main()
