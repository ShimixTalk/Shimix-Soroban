import unittest
import entry_review as policy
from test_entry_review import review

ZIGZAG=[100+(8 if i%2 else 0)+i for i in range(31)]  # ~8 % daily swings, still rising

class MarketAnalysisTests(unittest.TestCase):
 def test_volatility_measures_average_daily_move(self):
  self.assertAlmostEqual(policy.volatility([100,110]*8),(10+100/11)/2,1)
  self.assertIsNone(policy.volatility([100]*5))
 def test_too_agitated_asset_is_refused(self):
  r=review(closes=ZIGZAG,current=ZIGZAG[-1]+1)
  self.assertFalse(r['allowed']);self.assertTrue(any('agité' in x for x in r['reasons']))
 def test_bear_market_blocks_altcoins_but_not_calm_uptrend_alone(self):
  self.assertTrue(review(coin_id='solana')['allowed'])
  r=review(coin_id='solana',market_is_down=True)
  self.assertFalse(r['allowed']);self.assertTrue(any('baissier' in x for x in r['reasons']))
 def test_market_down_needs_bitcoin_below_average(self):
  self.assertTrue(policy.market_down(list(range(130,99,-1))))
  self.assertFalse(policy.market_down(list(range(70,101))))
  self.assertFalse(policy.market_down(None));self.assertFalse(policy.market_down([1]*5))
 def test_score_rewards_calm_uptrend_and_punishes_falling_market(self):
  up=list(range(70,101));down=list(range(130,99,-1))
  good=policy.analyse(up,55,97,90);bad=policy.analyse(down,25,105,115,market_is_down=True)
  self.assertEqual(good['verdict'],'Favorable');self.assertEqual(bad['verdict'],'Défavorable')
  self.assertTrue(0<=bad['score']<good['score']<=100);self.assertFalse(good['prediction'])
  self.assertTrue(all(isinstance(x,str) for x in good['points']))

if __name__=='__main__':unittest.main()
