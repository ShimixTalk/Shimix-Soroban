"""Fixed conservative entry checks, not a prediction or an auto-trained strategy."""
import math,datetime
VERSION='confirmed-entry-v2'
STABLE_IDS=frozenset(('tether','usd-coin','usd1-wlfi','dai','usds','ethena-usde','falcon-finance','global-dollar','usdd','paypal-usd','ripple-usd','gho','origin-dollar','bfusd','first-digital-usd','true-usd','frax','liquity-usd','usual-usd','usdgo','euro-coin'))
def finite(x):return type(x) in (int,float) and math.isfinite(x) and x>0

def volatility(closes,n=14):
 """Average absolute daily move in percent over the last n closes."""
 if len(closes)<n+1:return None
 tail=closes[-n-1:]
 return sum(abs(b/a-1) for a,b in zip(tail,tail[1:]))/n*100

def market_down(btc_closes):
 """Bitcoin below its 21-day average with a falling short trend: broad market risk."""
 if not isinstance(btc_closes,list) or len(btc_closes)<22:return False
 short=sum(btc_closes[-7:])/7;long=sum(btc_closes[-21:])/21
 return short<long and btc_closes[-1]<long

def analyse(closes,rsi_value,short,long,*,market_is_down=False):
 """Readable 0-100 score; a summary for people, not a prediction."""
 score=50;points=[]
 if short>long:score+=15;points.append('Tendance de fond haussière (moyenne 7 j au-dessus de 21 j)')
 else:score-=15;points.append('Tendance de fond baissière (moyenne 7 j sous 21 j)')
 if closes[-1]>long:score+=10;points.append('Cours au-dessus de sa moyenne 21 j')
 else:score-=10;points.append('Cours sous sa moyenne 21 j')
 if rsi_value>70:score-=15;points.append('RSI %.0f : surachat, risque de repli'%rsi_value)
 elif rsi_value<30:
  score+=10 if short>long else 0
  points.append('RSI %.0f : survente'%rsi_value+(', rebond possible' if short>long else ', mais la chute continue'))
 else:score+=5;points.append('RSI %.0f : zone normale'%rsi_value)
 vol=volatility(closes)
 if vol is not None and vol>6:score-=15;points.append('Très agité : %.1f %% de variation moyenne par jour'%vol)
 elif vol is not None and vol>4:score-=5;points.append('Agité : %.1f %% de variation moyenne par jour'%vol)
 elif vol is not None:points.append('Calme : %.1f %% de variation moyenne par jour'%vol)
 if market_is_down:score-=10;points.append('Marché global baissier (Bitcoin sous sa moyenne 21 j)')
 change30=(closes[-1]/closes[0]-1)*100
 score=max(0,min(100,round(score)))
 verdict='Favorable' if score>=65 else 'Neutre' if score>=45 else 'Défavorable'
 return dict(score=score,verdict=verdict,points=points,volatilityPercent=round(vol,2) if vol is not None else None,
             change30dPercent=round(change30,2),marketDown=bool(market_is_down),prediction=False)

def review(coin_id,closes,current,short,long,fee,spread,slippage,*,quote_at,now,market_is_down=False):
 reasons=[]
 try:
  stamp=datetime.datetime.fromisoformat(quote_at.replace('Z','+00:00'))
  if stamp.tzinfo is None or not -60<=(now-stamp).total_seconds()<=900:raise ValueError('Cours ancien ou futur')
 except (ValueError,TypeError,AttributeError):reasons.append('Fraîcheur du cours fournisseur non confirmée')
 if len(closes)<22 or not all(finite(x) for x in closes) or not all(finite(x) for x in (current,short,long)):
  return dict(version=VERSION,allowed=False,reasons=['Données insuffisantes ou invalides'])
 if coin_id in STABLE_IDS:reasons.append('Stablecoin connu exclu des nouveaux achats spéculatifs')
 if short<=long:reasons.append('Tendance haussière non confirmée (SMA7 ≤ SMA21)')
 if closes[-1]<=closes[-2]:reasons.append('Dernière clôture sans reprise confirmée')
 if current<closes[-1]:reasons.append('Rebond invalidé : cours actuel sous la dernière clôture')
 vol=volatility(closes)
 # The fixed 4% stop is noise when the asset moves more than that on an average day.
 if vol is not None and vol>4:reasons.append('Trop agité : %.1f %% par jour en moyenne, le stop de 4 %% serait touché par le simple bruit'%vol)
 if market_is_down and coin_id!='bitcoin':reasons.append('Marché global baissier : Bitcoin sous sa moyenne 21 jours')
 if any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=.1 for x in (fee,spread,slippage)):
  return dict(version=VERSION,allowed=False,reasons=reasons+['Coûts non confirmés'])
 exit_factor=(1-spread-slippage)*(1-fee)
 # The engine's exit thresholds use the fee-inclusive average entry cost.
 target_net=1.08*exit_factor-1;stop_net=.96*exit_factor-1
 ratio=target_net/abs(stop_net) if stop_net<0 else None
 if target_net<=0 or ratio is None or ratio<1.5:reasons.append('Objectif net insuffisant par rapport au risque net théorique')
 return dict(version=VERSION,allowed=not reasons,reasons=reasons or ['Tendance et reprise confirmées ; scénarios nets compatibles'],
             coinId=coin_id,lastClosedPrice=closes[-1],currentPrice=current,sma7=short,sma21=long,
             targetNetPercent=round(target_net*100,6),stopNetPercent=round(stop_net*100,6),
             theoreticalRewardRisk=round(ratio,6) if ratio is not None else None,
             prediction=False,limitation='Scénarios aux seuils, pas une probabilité ; gaps et retard possibles')

def exit_review(entry,quantity,proceeds,price):
 known=finite(entry)
 cost=entry*quantity if known else None
 return dict(entryCost=cost,netProceeds=proceeds,netPnl=proceeds-cost if known else None,
             priceAtDecision=price,basisKnown=known,simulation=True)
