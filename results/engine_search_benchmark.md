| Configurazione              | Nodi medi       | Tagli AB medi   | Tempo medio (ms)   |
|:----------------------------|:----------------|:----------------|:-------------------|
| Minimax puro (no pruning)   | 855.32 ± 165.65 | 0.00 ± 0.00     | 216.11 ± 48.56     |
| + Alpha-Beta                | 107.32 ± 9.67   | 26.06 ± 4.34    | 22.89 ± 1.82       |
| + KB nella valutazione      | 111.32 ± 12.92  | 26.04 ± 4.28    | 63.53 ± 7.92       |
| + KB nell'ordinamento mosse | 111.28 ± 12.90  | 26.04 ± 4.28    | 75.22 ± 10.31      |
| + KB nelle estensioni       | 178.14 ± 50.06  | 30.02 ± 6.08    | 122.87 ± 34.03     |
| + ML (sistema completo)     | 180.68 ± 56.59  | 28.84 ± 5.46    | 184.22 ± 59.02     |