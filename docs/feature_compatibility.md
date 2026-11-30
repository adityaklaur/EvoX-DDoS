# Cross dataset feature compatibility decision

Decision: direct CIC-DDoS2019 to CICIoT2023 transfer has NOT been executed. The IoT results come from a separately fitted model. They test framework reuse, not model transfer or E5 completion.

| Candidate mapping | Why a validated mapping is unavailable |
|---|---|
| Protocol to protocol_type | Potentially related codes, but one field alone cannot establish equivalent observation units or a useful common multivariate representation. |
| Flow Duration to flow_duration | The cleaned IoT v2 schema contains no flow_duration field. time_to_live is not a duration substitute. |
| Flow Packets/s to rate | Rate denominators and the aggregation unit require extractor-level verification; matching names or ranges is insufficient. |
| Packet Length Mean to mean_packet_size | Flow-level and packet-window-level summaries cannot be assumed interchangeable. |
| SYN Flag Count to syn_count or syn_flag_number | Count and presence/fraction features have different semantics; the cleaned schema also uses different numeric types. |
| Header lengths and inter-arrival statistics | Directionality, aggregation, units and window construction are not demonstrated to match. |

A sound E5 experiment needs a common feature extractor applied to raw captures from both environments, or independently verified equivalent features and units. Refitting preprocessing on IoT test data, filling absent fields with zeros or renaming columns would not validate transfer.

The official CIC-DDoS2019 page identifies CICFlowMeter-V3 for extraction. The official IoT page identifies DPKT among its extraction tools. Neither public table proves that superficially similar fields are equivalent.

Sources checked on 18 November 2026:
- https://www.unb.ca/cic/datasets/ddos-2019.html
- https://www.unb.ca/cic/datasets/iotdataset-2023.html
- https://www.kaggle.com/datasets/dhoogla/ciciotdataset2023

The verified IoT v2 file contains 38 numeric candidate predictor columns, three label columns, source_file and a rate repair indicator. source_file, every label representation and the repair indicator are excluded from training. There are no timestamps. Row groups and source files must not be presented as authenticated chronological episodes or independent experimental replicates.
