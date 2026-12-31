"""English versions of the reels (same topics and order as contenido.py)."""
import datetime as dt

import contenido as ES
from render import CTA, Aviso, Curva, Numero, Tarjetas, Texto, Titulo, NOMBRE, pct, pct_voz, VERDE, ROJO, BLANCO

MONTHS = "January February March April May June July August September October November December".split()
HASHTAGS = ("#copytrading #trading #gold #xauusd #forex #axi #algotrading #tradingbot #learntrading "
            "#tradingforbeginners #forexuk #forexsouthafrica #forexmalaysia #forexdubai #tradingasia")
RISK = ("⚠️ High risk: leveraged CFDs can make you lose money quickly. Past performance does not guarantee "
        "future results. Not financial advice. Performance fee: 20% on profits only. Axi copy trading is not available to US residents.")
BOTLINE = ("📖 English guide: lo-recomiendo.github.io/recommending/copy\n"
           "💬 Questions? Message @ATAlgoTradingbot")

# Spanish title -> (English title, [(voice, on-screen text), ...], intro)
EN = {
    "¿Qué es el copy trading?": ("What is copy trading?", [
        ("Copy trading means automatically copying the trades of another account.",
         "You automatically copy another account's trades"),
        ("When it opens a trade, your account opens the same one, scaled to your money.",
         "It opens a trade, you open the same one, at your scale"),
        ("Your money stays in your account, and you can stop copying anytime.",
         "Your money stays in your account. Stop anytime")],
        "Copy trading lets you copy another account's trades, in proportion to your capital."),
    "¿Qué es el trading?": ("What is trading?", [
        ("Trading is buying and selling an asset to profit from the price difference.",
         "Buy and sell to profit from the price difference"),
        ("If you buy and the price goes up, you win. If it goes down, you lose.", "Buy and it rises: you win. Falls: you lose"),
        ("You can also sell first and win if the price goes down.", "You can also win when the price falls")],
        "Trading explained for complete beginners."),
    "¿Qué es el trading algorítmico?": ("What is algorithmic trading?", [
        ("Algorithmic trading means trading with a program that follows rules written in advance.",
         "Trading with a program that follows fixed rules"),
        ("The rules say when to enter, when to exit and how much to risk.", "When to enter, when to exit, how much to risk"),
        ("The computer executes them on its own, no one needs to watch the screen.", "The computer executes them by itself")],
        "That's how AT Algo Gold Breakout works: clear rules, executed by a program."),
    "Tu cuenta, a tu nombre": ("Your account, in your name", [
        ("When you copy, you open your own Axi account, in your name.", "You open YOUR Axi account, in your name"),
        ("You deposit into your account. You never send money to me.", "You deposit into your account. Never to me"),
        ("I have no access to your account or your money.", "I have no access to your account or your money")],
        "With copy trading your money never leaves your account."),
    "Algorítmico vs. manual": ("Algorithmic vs. manual", [
        ("A manual trader gets tired, hesitates, and sometimes acts out of fear or greed.",
         "Manual: fatigue, doubt, fear and greed"),
        ("An algorithm applies the same rules every time, day and night.", "Algorithm: the same rules, always"),
        ("It reacts in milliseconds and never skips its plan.", "Reacts in milliseconds and sticks to the plan")],
        "The advantages of letting an algorithm execute the plan."),
    "¿Qué es el XAUUSD?": ("What is XAUUSD?", [
        ("XAUUSD is the price of gold in US dollars.", "XAU = gold · USD = US dollar"),
        ("If it goes up, gold is worth more dollars. If it goes down, less.", "Up: gold is worth more. Down: less"),
        ("The bot can trade both rises and falls.", "The bot trades both rises and falls")],
        "The market the bot trades, explained in 15 seconds."),
    "Cómo opera el bot": ("How the bot trades", [
        ("The bot looks for moments when gold stays quiet, inside a tight range.", "It waits for gold to stay in a range"),
        ("When price breaks out of that range with strength, it enters in that direction. That's a breakout.",
         "Strong break out of the range: it follows. Breakout"),
        ("For example: if price breaks the top of the range, it buys. If it breaks the bottom, it sells.",
         "Breaks the top: buy. Breaks the bottom: sell"),
        ("If the breakout is false, the trade closes at a loss. That's why not every trade wins.",
         "False breakout = losing trade. Not all trades win")],
        "The AT Algo Gold Breakout strategy explained with an example."),
    "No opera todos los días": ("It doesn't trade every day", [
        ("The bot doesn't trade just to trade.", "The bot doesn't trade just to trade"),
        ("It only enters when the market gives the breakout signal.", "It only enters on a market signal"),
        ("Days, even weeks, without trades are normal.", "Days or weeks without trades are normal")],
        "Fewer trades doesn't mean something is wrong: it means waiting for the signal."),
    "Sin rejilla ni martingala": ("No grid, no martingale", [
        ("A grid opens many trades against the price, hoping it comes back.",
         "Grid: many trades against the price, hoping it returns"),
        ("A martingale doubles the size after every loss.", "Martingale: doubles the size after each loss"),
        ("Both can look perfect for months and blow the account in a day. This bot uses neither.",
         "They look perfect… until they blow the account. This bot uses neither")],
        "Be wary of perfect curves: many hide a grid or a martingale."),
    "Tú decides cuánto": ("You decide how much", [
        ("In the Axi Copy Trading app you choose how much money to allocate.", "You choose how much to allocate"),
        ("Trades are copied in proportion to that amount.", "Trades are copied at your scale"),
        ("You can start small and adjust whenever you want.", "Start small and adjust anytime")],
        "You always control the amount."),
    "Lo que un bot NO hace": ("What a bot does NOT do", [
        ("A bot doesn't predict the future and doesn't always win.", "It doesn't predict the future or always win"),
        ("If the market changes, its rules can stop working for a while.", "If the market changes, it can do worse"),
        ("That's why real results and maximum drawdown matter.", "So check real results and max drawdown")],
        "Algorithmic doesn't mean risk-free."),
    "Comprar y vender": ("Buying and selling", [
        ("Buying, or going long, means winning if the price goes up.", "Buy (long): you win if it rises"),
        ("Selling, or going short, means winning if the price goes down.", "Sell (short): you win if it falls"),
        ("The bot does both, depending on which way gold breaks.", "The bot does both, depending on the breakout")],
        "Long and short, made simple."),
    "Cómo nace un bot": ("How a bot is born", [
        ("First, an idea: for example, buy when gold breaks out of a range.", "1. An idea: enter when gold breaks a range"),
        ("Then it becomes exact rules and gets programmed.", "2. It becomes rules and gets coded"),
        ("It's tested on past data, then on a real account with public results.", "3. Tested on the past, then live")],
        "The path from an idea to a live trading bot."),
    "¿Qué es un backtest?": ("What is a backtest?", [
        ("A backtest is testing the bot's rules on past prices.", "Testing the bot on past prices"),
        ("It shows how it would have behaved, with gains and drawdowns.", "See how it would have behaved"),
        ("But the past doesn't guarantee the future, so it's also measured live.",
         "The past is no guarantee: it's measured live")],
        "The test done before risking real money."),
    "El bot nunca duerme": ("The bot never sleeps", [
        ("The bot runs on a server that's on 24 hours a day.", "It runs on a server 24 hours"),
        ("So it doesn't miss a signal, even in the middle of the night.", "It doesn't miss night-time signals"),
        ("And you don't have to watch the chart.", "You don't have to watch the chart")],
        "Why an algorithm can watch the market better than a person."),
    "¿Qué es un lote?": ("What is a lot?", [
        ("A lot is the size of a trade.", "A lot is the size of a trade"),
        ("In gold, one standard lot is one hundred ounces.", "Gold: 1 standard lot = 100 ounces"),
        ("When copying, the app adjusts the size to the money you allocated.", "When copying, size adjusts to your money")],
        "Why your copy doesn't open the same size as the original account."),
    "Paras cuando quieras": ("Stop whenever you want", [
        ("You can stop copying at any time from the app.", "Stop copying anytime, from the app"),
        ("There's no lock-in and no contract with me.", "No lock-in, no contract with me"),
        ("Your money stays in your Axi account.", "Your money stays in your Axi account")],
        "Getting in and out is entirely up to you."),
    "¿Qué es el stop loss?": ("What is a stop loss?", [
        ("A stop loss closes a trade when the loss reaches a set limit.", "Closes the trade at a loss limit"),
        ("It keeps a bad trade from turning into a disaster.", "Stops a loss from growing out of control"),
        ("Even so, a price gap can jump past it.", "Still, a price gap can jump past it")],
        "The basic tool to limit losses."),
    "¿Qué es el take profit?": ("What is a take profit?", [
        ("A take profit closes the trade when it reaches a set profit.", "Closes the trade at the target profit"),
        ("Together with the stop loss, it defines how much can be won or lost.", "With the stop loss, it defines win and loss"),
        ("So every trade has a plan from the moment it opens.", "Every trade has a plan from the start")],
        "The other half of every trade."),
    "¿Qué es el apalancamiento?": ("What is leverage?", [
        ("Leverage lets you control positions larger than your money.", "Control positions larger than your money"),
        ("It magnifies profits, and losses too.", "It magnifies profits… and losses"),
        ("That's why the amount you choose to copy is your risk control.", "The amount you copy is your risk control")],
        "Leverage multiplies in both directions."),
    "Margen y margin call": ("Margin and margin call", [
        ("Margin is the money the broker sets aside to keep a trade open.", "Margin: money set aside to keep a trade open"),
        ("If losses eat that margin, the broker closes trades automatically.", "If losses eat it, the broker closes trades"),
        ("That's why you shouldn't copy with your whole balance.", "So don't copy with your whole balance")],
        "What happens when an account runs out of margin."),
    "Retiros: los haces tú": ("Withdrawals: you make them", [
        ("Withdrawals are made from your own Axi portal.", "You withdraw from YOUR Axi portal"),
        ("Only you can request a withdrawal from your account.", "Only you can request a withdrawal"),
        ("I can't move, withdraw or touch your money.", "I can't move or withdraw your money")],
        "Your money moves only when you decide."),
    "¿Qué es el drawdown?": ("What is drawdown?", [
        ("Drawdown is the biggest drop an account has had from a peak.", "The biggest drop from a peak"),
        ("It tells you how much you'd have had to endure in the worst streak.", "How much you'd endure in the worst streak"),
        ("Before copying anyone, check the drawdown, not just the profit.", "Before copying anyone, check the drawdown")],
        "Profit is half the story. Drawdown is the other half."),
    "Copia proporcional": ("Proportional copying", [
        ("Your copy follows the trades in proportion to the money you allocated.", "Your copy follows trades proportionally"),
        ("If the original account moves three percent, your copy moves about the same.",
         "Original moves 3%, your copy moves about the same"),
        ("There can be small differences from entry price and minimum lot size.", "Small price and size differences can occur")],
        "Why your result is similar, but not identical, to the original account."),
    "¿Qué copio exactamente?": ("What exactly do I copy?", [
        ("The only thing copied is the bot's trades.", "Only the bot's trades are copied"),
        ("I don't see your personal data or your balance.", "I can't see your personal data or balance"),
        ("The connection is handled by Axi's platform, not by me.", "Axi handles the connection, not me")],
        "Copy trading is copying trades, not handing over your account."),
    "¿Qué es el spread?": ("What is the spread?", [
        ("The spread is the difference between the buy and sell price.", "Difference between buy and sell price"),
        ("It's a cost you pay on every trade.", "It's a cost on every trade"),
        ("In gold it widens during big news.", "In gold it widens on big news")],
        "A cost almost nobody looks at."),
    "Horarios del oro": ("Gold trading hours", [
        ("Gold trades almost twenty-four hours, Monday to Friday.", "Almost 24 hours, Monday to Friday"),
        ("It moves most when London and New York open.", "Most movement at London and New York opens"),
        ("On weekends the market is closed.", "Weekends: closed")],
        "When gold moves and when it rests."),
    "Noticias y oro": ("News and gold", [
        ("Data like inflation or Fed rates move gold a lot.", "Inflation and Fed rates move gold"),
        ("In those minutes price can jump in any direction.", "Price can jump in any direction"),
        ("That's why some days are far from normal.", "That's why some days are unusual")],
        "Why gold sometimes moves so much."),
    "La comisión, clara": ("The fee, clearly", [
        ("The performance fee is twenty percent, on profits only.", "20% on profits only"),
        ("Axi calculates and deducts it. You see it in the app.", "Axi calculates it, you see it in the app"),
        ("If the copy doesn't profit, there's no fee.", "No profit, no fee")],
        "No hidden charges: everything shows in the Axi app."),
    "¿Por qué un bot?": ("Why a bot?", [
        ("The account is traded by a bot with fixed rules, without emotions.", "A bot trades fixed rules, no emotions"),
        ("It doesn't get tired, scared, or chase losses.", "No fatigue, no fear, no chasing losses"),
        ("But a bot also loses. No strategy always wins.", "But it also loses. No strategy always wins")],
        "A bot removes emotions, not risk."),
    "Ganancia vs. riesgo": ("Profit vs. risk", [
        ("An account that wins a lot quickly usually risks a lot.", "Fast profits usually mean high risk"),
        ("Always compare profit with maximum drawdown.", "Compare profit with max drawdown"),
        ("If the drawdown is bigger than the profit, think twice.", "If drawdown beats profit, be careful")],
        "A simple rule to compare accounts."),
    "Interés compuesto": ("Compounding", [
        ("When profits are reinvested, they grow on what you already earned.", "Profits grow on past profits"),
        ("But losses compound too.", "Losses compound too"),
        ("Losing fifty percent requires gaining one hundred percent to get back.", "Lose 50% and you need +100% to recover")],
        "Why protecting capital matters so much."),
    "Cómo elegir a quién copiar": ("How to choose who to copy", [
        ("Don't look only at profit. Look at the worst drop.", "Don't just look at profit: check the worst drop"),
        ("Check how long it has been trading and whether results are verified.", "How long? Verified results?"),
        ("And be wary of anyone promising guaranteed profits.", "Beware of guaranteed-profit promises")],
        "Three things to check before copying anyone."),
    "¿Axi es un broker regulado?": ("Is Axi a regulated broker?", [
        ("Axi has operated since 2007 and holds licences from regulators like the UK FCA and Australia's ASIC.",
         "Axi: since 2007, licensed by FCA (UK) and ASIC (Australia)"),
        ("But your protection depends on which Axi entity opens your account, based on your country.",
         "Protection depends on the Axi entity for your country"),
        ("Check it in your agreement, and remember: no regulator protects you from trading losses.",
         "Check your agreement. No regulator protects you from trading losses")],
        "Regulated, yes, but protection varies by country and by the entity that opens your account."),
    "Cuánto asignar": ("How much to allocate", [
        ("Don't put all your money into a single strategy.", "Don't put everything in one strategy"),
        ("Many people start with a small part of their capital.", "Start with a small part"),
        ("And increase it only if results hold up over time.", "Increase only if results hold up")],
        "Diversification applies to copy trading too."),
    "Las semanas malas también cuentan": ("Bad weeks count too", [
        ("Every strategy has losing weeks. This one too.", "Every strategy has losing weeks"),
        ("That's why I publish every week, not just the good ones.", "I publish every week, not just the good ones"),
        ("If a drop would keep you up at night, you're copying too much.", "If a drop keeps you up at night, copy less")],
        "Transparency, in good times and bad."),
    "Paciencia": ("Patience", [
        ("One week doesn't say much about a strategy.", "One week doesn't say much"),
        ("What matters is how it behaves over months.", "What matters is months"),
        ("That's why I publish everything, so you can judge with data.", "I publish everything so you judge with data")],
        "Trading is measured in months, not days."),
    "Emociones": ("Emotions", [
        ("The most common mistake is to stop copying right after a loss.", "Common mistake: stopping after a loss"),
        ("Or to raise the amount right after a winning streak.", "Or raising the amount after a winning streak"),
        ("Decide your plan in advance, and stick to it.", "Decide your plan first and stick to it")],
        "The bot has no emotions. You do: plan ahead."),
    "Riesgo primero": ("Risk first", [
        ("Start with a small amount you can afford to lose.", "Start small: what you can afford to lose"),
        ("Never copy with money you need to live.", "Never use money you need to live"),
        ("Watch how it behaves for a few weeks before increasing.", "Watch for a few weeks before increasing")],
        "The first rule of copy trading: protect your capital."),
    "Los resultados son públicos": ("Results are public", [
        ("Every Sunday I publish the week's results, good or bad.", "Every Sunday: the week's results, good or bad"),
        ("The numbers come from Myfxbook, not edited screenshots.", "The numbers come from Myfxbook"),
        ("So you can decide with data, not promises.", "Decide with data, not promises")],
        "Weekly results, verified, unfiltered."),
    "Cómo copiar en Axi": ("How to copy on Axi", [
        ("First, open your Axi account and deposit.", "1. Open your Axi account and deposit"),
        ("Then download the Axi Copy Trading app.", "2. Download the Axi Copy Trading app"),
        (f"Search {NOMBRE}, choose the amount and tap copy.", f"3. Search “{NOMBRE}”, choose the amount, tap Copy")],
        "Three steps to copy the account from the Axi app."),
    "La app Axi Copy Trading": ("The Axi Copy Trading app", [
        ("In the app you see each strategy's statistics before copying.", "See the stats before copying"),
        ("You see the copied trades in real time.", "See copied trades in real time"),
        ("And from there you adjust the amount or stop copying.", "Adjust the amount or stop copying right there")],
        "All the control is on your phone."),
    "Por qué no prometo ganancias": ("Why I don't promise profits", [
        ("Nobody can guarantee profits in trading. Nobody.", "Nobody can guarantee trading profits"),
        ("What I can do is show real results, every week.", "What I do: show real results every week"),
        ("You decide with that data.", "You decide with that data")],
        "If someone promises guaranteed profits, walk away."),
    "¿Por qué oro?": ("Why gold?", [
        ("The bot only trades gold against the dollar, XAUUSD.", "It only trades gold vs dollar: XAUUSD"),
        ("Gold moves a lot every day, and that creates opportunities.", "Gold moves a lot every day"),
        ("But those big moves can also go against you.", "Those big moves can also go against you")],
        "Gold: lots of movement, in both directions."),
}


def _date(iso):
    d = dt.date.fromisoformat(iso)
    return f"{MONTHS[d.month - 1]} {d.day}"


def educativo(indice):
    es_title = ES.TEMAS[ES.indice_tema(indice)][0]
    title, steps, intro = EN[es_title]
    nxt = EN[ES.TEMAS[ES.indice_tema(indice + 1)][0]][0]
    from graficos import Grafico
    from render import CTAEdu
    from lecciones import ampliar
    steps, graf = ampliar(es_title, steps, "en", ES.GRAFICOS.get(es_title, {}))
    scenes = [Titulo(title.rstrip("?") + ".", titulo=title, sub=NOMBRE)]
    scenes += [Grafico(v, cuerpo=t, tipo=graf[k]) if k in graf else Texto(v, cuerpo=t) for k, (v, t) in enumerate(steps)]
    scenes += [CTAEdu(f"Tomorrow you learn: {nxt.rstrip('?')}. And if you want the bot to trade for you, open your "
                      f"Axi account with the link in my bio.", siguiente=nxt),
               Aviso("It's high risk. Past performance does not guarantee future results.")]
    caption = (f"📚 {title}\n\n{intro}\n\n🔜 Tomorrow: {nxt}\nFollow to learn trading and copy trading from zero.\n\n"
               f"🤖 Want the bot to trade for you? Open your Axi account and copy {NOMBRE}: link in bio\n{BOTLINE}\n\n"
               f"{RISK}\n\n{HASHTAGS}")
    return scenes, caption


def semanal(s):
    wk, tot, dd = s["semana"], s["total"], s["dd"]
    scenes = [Titulo(f"Weekly results of {NOMBRE}.", titulo="Weekly results", sub=f"as of {_date(s['fecha'])}"),
              Numero(f"This week the account {'gained' if wk >= 0 else 'lost'} {pct_voz(abs(wk))}.",
                     etiqueta="This week", valor=wk, sub="Last 7 days")]
    if wk < 0:  # losing week: put it in perspective, no promises
        scenes.append(Texto("One bad week doesn't define the journey. Losses are part of any real strategy, "
                            "and the risk of every trade is set before entering.",
                            titulo="One bad week doesn't define the journey",
                            cuerpo="Losses are part of any real strategy. The risk of every trade is set before entering."))
    import stats as _st
    mes = _st.mes_en_curso(s)
    month = MONTHS[int(s["fecha"][5:7]) - 1]
    if mes is not None:
        scenes.append(Numero(f"So far in {month}, it's {'up' if mes >= 0 else 'down'} {pct_voz(abs(mes))}.",
                             etiqueta=f"So far in {month}", valor=mes, sub="Month to date"))
    if s.get("curva") and len(s["curva"]) > 5:
        scenes.append(Curva(f"Since the start, growth is {pct_voz(tot)}.", etiqueta=f"Growth since {_date(s['inicio'])}",
                            valores=[v for _, v in s["curva"]]))
    else:
        scenes.append(Numero(f"Since the start, growth is {pct_voz(tot)}.", etiqueta="Since start", valor=tot))
    items = [("This week", pct(wk), VERDE if wk >= 0 else ROJO)]
    if mes is not None:
        items.append((f"{month} so far", pct(mes), VERDE if mes >= 0 else ROJO))
    items += [("Total growth", pct(tot), VERDE if tot >= 0 else ROJO), ("Max drawdown", pct(dd, False), ROJO)]
    if s.get("mensual"):
        items.append(("Monthly average", pct(s["mensual"]), VERDE if s["mensual"] >= 0 else ROJO))
    if s.get("dias") and len(items) < 5:
        items.append(("Days trading", str(s["dias"]), BLANCO))
    scenes += [Tarjetas(f"Maximum drawdown has been {pct_voz(dd)}. So yes, there are bad weeks too.", items=items),
               CTA(f"If you want to see it, search {NOMBRE} on Axi Copy Trading. The link is in my bio."),
               Aviso("Remember: it's high risk and past performance does not guarantee future results.")]
    caption = (f"📊 Week to {_date(s['fecha'])}: {pct(wk)}\n"
               + (f"🗓️ {month} so far: {pct(mes)}\n" if mes is not None else "")
               + f"📈 Total since start: {pct(tot)} · Max drawdown: {pct(dd, False)}\n"
               + ("📉 One bad week doesn't define the journey: what matters is controlled risk and months of results.\n"
                  if wk < 0 else "")
               + f"🤖 {NOMBRE} — gold trading bot (XAUUSD)\n🔎 Data from {s.get('fuente', 'Myfxbook')}\n\n"
               f"👉 How to copy it on Axi: link in bio\n{BOTLINE}\n\n{RISK}\n\n{HASHTAGS}")
    return scenes, caption


def mensual(s, desde, hasta):
    import stats as st
    month = MONTHS[hasta.month - 1]
    g = st.ganancia_entre(s, desde, hasta)
    tot, dd = s["total"], s["dd"]
    scenes = [Titulo(f"{month} report of {NOMBRE}.", titulo=f"{month} report", sub=str(hasta.year)),
              Numero(f"In {month} the account {'gained' if g >= 0 else 'lost'} {pct_voz(abs(g))}.",
                     etiqueta=f"{month} result", valor=g, sub="Data from Myfxbook")]
    if s.get("curva") and len(s["curva"]) > 5:
        scenes.append(Curva(f"Since the start, growth is {pct_voz(tot)}.", etiqueta=f"Growth since {_date(s['inicio'])}",
                            valores=[v for _, v in s["curva"]]))
    scenes += [Tarjetas(f"Maximum historical drawdown is {pct_voz(dd)}.",
                        items=[(f"{month} result", pct(g), VERDE if g >= 0 else ROJO),
                               ("Total growth", pct(tot), VERDE if tot >= 0 else ROJO),
                               ("Max drawdown", pct(dd, False), ROJO),
                               ("Monthly average", pct(s.get("mensual", 0)), BLANCO)]),
               CTA(f"You can copy it on Axi Copy Trading as {NOMBRE}. Link in my bio."),
               Aviso("Remember: it's high risk and past performance does not guarantee future results.")]
    caption = (f"🗓️ {month} {hasta.year} report: {pct(g)}\n📈 Since start: {pct(tot)} · Max drawdown: {pct(dd, False)}\n"
               f"🤖 {NOMBRE} — gold trading bot (XAUUSD)\n🔎 Data from Myfxbook\n\n"
               f"👉 How to copy it on Axi: link in bio\n{BOTLINE}\n\n{RISK}\n\n{HASHTAGS}")
    return scenes, caption


import nuevos as _nuevos  # noqa: E402
EN.update(_nuevos.EN)
import ideas_yt as _ideas  # noqa: E402
EN.update(_ideas.EN)
import copia_axi as _copia  # noqa: E402
EN.update(_copia.EN)
_missing = [t for t in {x[0] for x in ES.TEMAS} if t not in EN]
assert not _missing, _missing
