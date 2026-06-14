# Technical debt


## DT-DUNE-002 — Generic CEX Netflow Non-EVM Native Assets

Status: Deferred  
Priority: Medium

Sprint 86Y.15.1 implements Bitcoin native BTC and EVM stablecoin CEX netflows. Native SOL/BNB/AVAX/MATIC/etc. CEX netflows require chain-specific adapters and validation against Dune transfer/label schemas. Do not infer native asset coverage from stablecoin coverage.
