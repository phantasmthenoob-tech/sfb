# AI Market Simulator: corrected science fair write-up

Rationale: (Why is this project important? Include a brief summary of the background that supports your research problem and explain why this research is important scientifically and if applicable, explain any societal impact of your research.)

Financial markets produce large amounts of data, making it difficult to determine which information and strategies are most useful for making trading decisions. Artificial intelligence can analyze market trends and sentiment, while machine learning can identify patterns from historical data. However, comparing these approaches fairly requires consistent testing conditions. This project aims to develop an AI Market Simulator where four automated trading agents compete using the same market data and starting capital under controlled execution and cost rules. By comparing rule-based strategies with a neural network that trains and updates as the simulation progresses, the project explores how different AI approaches perform over time. The simulator provides a contained way to evaluate automated trading systems without risking real money. It also makes the comparison checkable, because the data window, the cost model and the evaluation rules are the same for every model, and every result can be traced back to recorded orders and portfolio values.

Hypothesis/Engineering Goal: (State your HYPOTHESIS(ES), RESEARCH QUESTION(S), ENGINEERING GOAL(S), EXPECTED OUTCOMES. How is this related to your reasons for choosing this project?)

The goal of this project is to develop a reproducible AI Market Simulator that compares automated trading strategies under identical market conditions. I expect the neural network to identify patterns that may not be captured by the rule-based strategies, although it may not consistently outperform them. The project will evaluate the strengths and weaknesses of each approach using historical market data and measurable performance metrics. A secondary expectation is that no single model will win on every measure, so the comparison will report return, drawdown, Sharpe ratio, turnover and forecasting quality rather than a single score.

Materials: (List the materials you will be using, including chemicals and amounts and concentrations. Include where you purchased any bacteria or other potentially hazardous biological agents. If you used E. coli k-12, make sure to list that as the material.)

- Computer capable of running Python and a web browser
- Python 3.12.3
- FastAPI backend
- React, TypeScript, and Vite frontend
- SQLite database for storing market data, predictions, orders, trades, and portfolio records
- scikit-learn 1.9.1 for the neural network and the tree baselines (the version recorded by the experiment run, not assumed)
- NumPy 2.5.4 and other Python data-processing libraries (also recorded by the experiment run)
- pytest for the automated backend tests
- Yahoo Finance historical market data accessed through the project's data collection software
- 120 stock tickers and 8 benchmark ETFs
- Historical daily market data covering the selected replay and experiment periods
- Internet connection for downloading data and accessing the deployed simulator

Use of AI: A small amount of generative AI was used to assist with coding, debugging, and understanding technical concepts. Its use is documented in the bibliography, and every result reported here comes from the simulator's recorded experiments rather than from AI-generated claims.

AI development tools: scikit-learn (MLPRegressor for the Neural AI ranking model, plus RandomForestRegressor and HistGradientBoostingRegressor for the two tree baselines), NumPy for feature engineering and scoring, rule-based Price/News/Combined heuristic agents as competing strategies, and a walk-forward training loop with chronological validation and percentile signal mapping for live retraining.

Procedure: (Detail all procedures and experimental design including any AI use, methods for data collection, and when applicable, the source of data used. Describe your project delineating what you will do and what will be done by your mentor.)

Collect market data: Obtain historical daily stock price and volume data from Yahoo Finance. Store the data in an SQLite database so that each simulation can use the same historical information. Align all tickers to one shared trading calendar, and fall back to deterministic sample data if the download fails so the interface and the accounting stay usable. Fallback sample data is used only for interface and system testing, not for the reported historical experiment. The experiment itself refuses partial data rather than substituting sample data.

Develop the trading agents:

- Implement four automated strategies: Price AI, which analyzes technical indicators and price trends; News AI, which analyzes simulated news sentiment; Combined AI, which blends the Price AI and News AI signals with fixed weights of 0.9 and 0.1 (the news score is scaled by a constant 1.5 before blending, and the weights do not change during a run); and Neural AI, which uses a machine-learning neural network to rank stocks from 26 point-in-time market and sentiment features.
- In the live simulator the agents use an aggressive risk profile: they can buy, sell and short stocks, hold larger positions and hold more names. The offline experiment keeps every model long-only under one shared rule, so the reported comparison is not changed by short selling. The manual account can always short.
- In the aggressive live profile the three rule-based agents target up to 25 percent of equity per position and hold up to four or five names, and Neural AI targets up to 20 percent per name with up to five names. Setting `RISK_PROFILE=standard` restores the older long-only, 13 to 16 percent sizing and the ten-name Neural basket.
- In the experiment, the two tree baselines use a compact 11-feature version of the same inputs, while Neural AI uses all 26 features.

Prepare the simulation: Give each agent an identical starting balance of $10,000. Ensure that all agents use the same market data and simulated news, and that the same transaction costs and trading restrictions apply wherever they can trade. Transaction costs are 5 basis points per side, and open shorts accrue an 8 percent annual borrow charge. In the aggressive live profile, risk limits allow a single long position up to 100 percent of equity, a single short at 20 percent, and total short exposure at 50 percent. These higher live limits do not change the offline experiment, which still caps each position at 10 percent.

The live simulator and the walk-forward experiment deliberately differ here, and that distinction matters. In the live simulation, each agent uses its own strategy-specific position sizing and hold limits. In the walk-forward experiment, every model is reduced to a daily cross-sectional percentile score and then put through the same entry and exit rule: buy names scoring at or above the 82nd percentile, up to ten positions at 10 percent of equity each, sell when a name falls below the 50th percentile, and fill at the next bar's open. Portfolio construction is therefore held constant and the scores are what get compared.

Run historical simulations: Advance the simulation one daily market bar at a time. Agents can only access information available at the current point in the simulation. Orders execute at the next market bar's opening price to prevent agents from using future prices when making decisions.

Train the neural network: Allow Neural AI to train using previously recorded data. As the simulation progresses, automatically retrain it at scheduled intervals. Training data must stop at the current simulation point, and the updated model can only make predictions on future, unseen bars. A model trained through a bar is never used to score that bar or anything earlier.

Record results: Store predictions, orders, executed trades, fees, portfolio values, and model validation results in the database. Repeat the simulations under the same conditions to support consistent comparisons.

Analyze performance: Compare the models using total return, maximum drawdown, Sharpe ratio, win rate, trading activity, turnover, forecast accuracy, rank information coefficient and top-10 excess return.

Risk and Safety: (Identify any potential risks and safety precautions needed.)

This project does not involve real financial transactions or the use of real money. All trading takes place in a simulated environment using historical market data. The main risks are related to computer use, data accuracy, and software errors. I will use normal computer safety practices, protect account credentials and API keys, and avoid publishing private information. The deployed simulator has no user accounts and no brokerage connection.

Data Analysis: (Describe how you will analyze or compare your data to determine your results. Will you use tables, graphs or formulas?)

The performance of the models will be compared using tables, graphs, and calculated performance metrics:

- Total Return: the percentage change in portfolio value from the initial $10,000.
- Maximum Drawdown: the largest percentage decline from a previous portfolio peak.
- Sharpe Ratio: return per unit of volatility.
- Win Rate: the percentage of completed trades that were profitable.
- Trade Count: how frequently each model places trades.
- Forecast Accuracy: the share of each agent's settled five-session calls whose recorded direction matched the way the price actually moved. Every agent records up or down calls for its five strongest names each day, so the scorecard covers all four automated agents; for Neural AI that direction is taken from its ranking score rather than from a separate classifier, so it measures ranking-driven calls, not a standalone directional model.
- Rank Information Coefficient (Rank IC): how well the neural network's predictions rank future stock performance, measured from the model's validation results in the live Models view, not from the walk-forward experiment.
- Top-10 Excess Return: on each validation day, the equal-weight forward five-session return of the ten highest-scored stocks minus the equal-weight forward five-session return of the full scored-stock universe, averaged across days and reported in basis points. It is calculated from the neural model's validation results in the live Models view, not from the walk-forward experiment.

The results are displayed through portfolio equity curves, performance tables, and comparison graphs. Neural AI's training and validation results are also recorded to determine whether its predictions are useful on data it has not previously seen.

The reported results come from the walk-forward experiment, which uses 10 years of daily data, five expanding-window folds, a 5-session label horizon, and a purge that excludes any training label ending inside the validation period. Purging prevents a training label whose five-session future reaches into the validation period, so no training row can learn from the period it is being judged on. The experiment's $20,000 target is simply twice the starting capital; it is a fixed reference point for the results, not a claim about what a strategy should earn. Every model uses the identical rule: entries at or above the 82nd percentile, a ten-position cap at 10 percent of equity per name, exits below the 50th percentile, next-open fills, and 5 basis points per side. The out-of-sample evaluation period is November 15, 2021 through November 13, 2026. The live dashboard runs the four agents continuously and reports its own leaderboard, which depends on the selected replay window. Rank IC and Top-10 Excess Return are calculated by the live model registry and shown in the Models view; they are not part of the experiment's fold results.

The benchmark's maximum drawdown is not tracked in the experiment output, which reports its return only, so the drawdown ranking above covers the six models and not SPY. Results are interpreted cautiously. Historical performance does not guarantee future performance, and a single walk-forward pass cannot rule out luck. The news headlines are simulated rather than archived, the current stock universe does not include delisted companies, and the cost model does not include spreads, market impact or capacity.

Project Abstract

This project involved developing an AI Market Simulator to compare automated trading strategies using historical stock market data. The goal was to evaluate how price analysis, news sentiment, combined strategies, two tree-based baselines, and a neural network perform under identical simulated market conditions.

The simulator was built using Python, FastAPI, React, and SQLite. Four live agents were developed: Price AI, News AI, Combined AI, and Neural AI. Each began with $10,000 in simulated capital. Price AI analyzed technical indicators and market trends, News AI used simulated headline sentiment, Combined AI blended both approaches, and Neural AI used a neural network trained on 26 historical market features. The controlled walk-forward experiment additionally tracked two tree-based baselines, Random Forest and Gradient Boosting, plus a buy-and-hold SPY benchmark.

The walk-forward experiment evaluated every model out of sample from November 15, 2021 through November 13, 2026. Trades were executed at the following trading day's opening price, with 5 basis points per side in transaction costs. No real money was used.

The experiment tracked results for all six models. Combined AI returned 133.46%, Price AI 101.45%, Gradient Boosting 94.84%, Random Forest 80.61%, Neural Network 64.48%, and News AI 22.57%, against a 61.29% buy-and-hold SPY benchmark. Combined AI achieved the highest return and the lowest maximum drawdown among the six evaluated models, at 16.40%, while News AI had the highest maximum drawdown at 28.37%. The benchmark reports return only, so it is not part of the drawdown comparison. Only Price AI and Combined AI reached the $20,000 target overall, which represents doubling the starting capital. However, no model achieved a 100% return in any individual fold; the best single fold was Combined AI at 46.63%. Each model runs one continuous equity curve across the whole out-of-sample period, and the portfolio is never reset between folds. The fold returns are consecutive segments of that single curve, so the overall return is measured on the whole period and can exceed any individual fold's return.

These results suggest that combining different types of market signals can improve simulated returns under the tested conditions. Price AI and Combined AI beat the benchmark, as did the tree baselines and the neural network, while News AI did not. They do not show that the neural network is the strongest approach. Returns and risk largely moved together in this run, so the ranking should not be read as proof that one model is safer than another. The project demonstrates how automated strategies can be compared under controlled, recorded conditions. A small amount of generative AI was used to assist with coding; every number reported here comes from the simulator's recorded output.

Bibliography:

Aroussi, R. (n.d.). yfinance [Computer software]. GitHub. https://github.com/ranaroussi/yfinance

Bailey, D. H., Borwein, J. M., López de Prado, M., & Zhu, Q. J. (2017). The probability of backtest overfitting. *The Journal of Computational Finance*, 20(4), 39–69. https://doi.org/10.21314/JCF.2016.322

Codebuff. (2026). Buffy, AI coding assistant [Generative AI tool]. https://codebuff.com

López de Prado, M. (2018). *Advances in financial machine learning*. John Wiley & Sons.

scikit-learn developers. (n.d.). MLPRegressor. https://scikit-learn.org/stable/modules/generated/sklearn.neural_network.MLPRegressor.html

SQLite. (n.d.). Write-ahead logging. https://www.sqlite.org/wal.html

White, H. (2000). A reality check for data snooping. *Econometrica*, 68(5), 1097–1126. https://doi.org/10.1111/1468-0262.00152

Yahoo Finance. (n.d.). Historical data. https://finance.yahoo.com/
