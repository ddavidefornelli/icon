Profondita' 2. Pesi scelti su 500 posizioni di validazione: ml_weight = 0.35, kb_tactical = 0.0.

|                     | Accordo con Stockfish (10 x 200)   | p vs sistema completo (t appaiato, Holm)   |
|:--------------------|:-----------------------------------|:-------------------------------------------|
| Solo euristica      | 0.259 ± 0.037                      | 0.00029                                    |
| Euristica + KB      | 0.269 ± 0.025                      | 0.0042                                     |
| Euristica + ML      | 0.274 ± 0.033                      | 0.052                                      |
| Euristica + KB + ML | 0.287 ± 0.029                      | —                                          |

Griglia sulla validazione:

|   ml_weight |   kb_tactical |   accordo |
|------------:|--------------:|----------:|
|        0.35 |             0 |     0.322 |
|        0.35 |            10 |     0.322 |
|        0.35 |            25 |     0.298 |
|        0.35 |            50 |     0.278 |
|        0.7  |             0 |     0.322 |
|        0.7  |            10 |     0.314 |
|        0.7  |            25 |     0.312 |
|        0.7  |            50 |     0.294 |
|        1    |             0 |     0.272 |
|        1    |            10 |     0.272 |
|        1    |            25 |     0.272 |
|        1    |            50 |     0.272 |
