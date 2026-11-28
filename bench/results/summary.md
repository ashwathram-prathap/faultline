# Measured benchmark summary

Source: `8c865d365b040a71aae0f974a2bd6c47ecbee638`

| Sensor / fault | Controller | Complete | Collision | Timeout | Mean completion s |
|---|---|---:|---:|---:|---:|
| range / delay | baseline | 13/20 | 7/20 | 0/20 | 13.89 |
| range / delay | robust | 20/20 | 0/20 | 0/20 | 16.04 |
| range / dropout | baseline | 9/20 | 11/20 | 0/20 | 14.06 |
| range / dropout | robust | 20/20 | 0/20 | 0/20 | 16.04 |
| range / bias | baseline | 4/20 | 16/20 | 0/20 | 14.29 |
| range / bias | robust | 4/20 | 16/20 | 0/20 | 14.29 |
| odometry / delay | baseline | 20/20 | 0/20 | 0/20 | 13.33 |
| odometry / delay | robust | 20/20 | 0/20 | 0/20 | 16.17 |
| odometry / dropout | baseline | 20/20 | 0/20 | 0/20 | 13.56 |
| odometry / dropout | robust | 20/20 | 0/20 | 0/20 | 16.17 |
| odometry / bias | baseline | 20/20 | 0/20 | 0/20 | 13.40 |
| odometry / bias | robust | 20/20 | 0/20 | 0/20 | 13.40 |

Replay agreement: 240/240.
Throughput: 24.53 runs/s; 314.76 simulated s/wall s.
Reduction events: 6 → 6; duration: 22.211 → 11.105 s; evaluations: 54.
