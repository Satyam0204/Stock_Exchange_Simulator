# Stock Market Data Engineering Pipeline on GCP + Databricks

A compact end-to-end **batch and near-real-time stock market data engineering project** built on **Google Cloud Platform and Databricks**.

The project is centered on Databricks and brings together **GCS, Pub/Sub, Unity Catalog, Auto Loader, Delta Lake, Change Data Feed, Structured Streaming, Workflows, and Databricks AI/BI dashboards** in one Lakehouse architecture.

---

## Architecture

![Stock Market Data Engineering Architecture](https://github.com/user-attachments/assets/4eeb82f9-4e34-4ddd-b2c9-6923c191bf4a)

The project contains two ingestion paths:

**Batch**  
Historical Stock Data → GCS → Auto Loader → Bronze → Silver → Gold

**Streaming**  
Python Event Generator → Pub/Sub → Structured Streaming → Bronze → Silver → Gold → Dashboard

Databricks handles the primary transformation, incremental processing, and analytics workloads across both flows.

---

## Tech Stack

| Area | Technology |
|---|---|
| Cloud | Google Cloud Platform |
| Storage | Google Cloud Storage |
| Messaging | Google Cloud Pub/Sub |
| Data Platform | Databricks |
| Storage Format | Delta Lake |
| Governance | Unity Catalog |
| Batch Ingestion | Auto Loader |
| Processing | PySpark / Spark SQL |
| Streaming | Spark Structured Streaming |
| Incremental Processing | Delta Change Data Feed |
| Orchestration | Databricks Workflows |
| Analytics | Databricks AI/BI Dashboard |

---

## Batch Pipeline

Historical NIFTY stock-market data is stored in GCS and exposed to Databricks through a **Unity Catalog Volume**.

Auto Loader incrementally discovers newly arriving files and ingests them into the Bronze Delta layer.

### Bronze

Preserves source data along with ingestion and lineage metadata.

### Silver

Cleans and standardizes the data and calculates analytical metrics such as:

- Daily returns
- Previous closing price
- Moving averages
- Rolling volatility
- Stock trend classification

Silver is processed incrementally using **Delta Change Data Feed and MERGE**. Historical context is included where window-based calculations require previous records.

### Gold

Provides curated analytical datasets at:

- Stock level
- Sector level
- Overall market level

Gold is also incremental, with only dates affected by new or changed Silver records being recalculated.

---

## Streaming Pipeline

A local Python generator publishes simulated stock-market events to **Google Cloud Pub/Sub**.

Databricks consumes the Pub/Sub subscription using **Spark Structured Streaming**.

The Pub/Sub setup also includes a **dead-letter configuration** for failure handling, although the dead-letter stream is not consumed by Databricks in the current implementation.

### Streaming Bronze

Stores raw market events together with Pub/Sub metadata and the original payload.

Invalid and duplicate records are deliberately retained at this layer.

### Streaming Silver

Handles:

- Data-quality validation
- Invalid-record filtering
- Standardization
- Event deduplication
- Event-time watermarking
- Trade-value calculations

The event generator intentionally produces duplicate, invalid, and late-arriving events so these scenarios can be tested.

### Streaming Gold

Aggregates valid events into **5-minute event-time windows** and produces metrics including:

- Trade count
- Total volume
- Total traded value
- Average price
- Minimum price
- Maximum price

---

## Incremental Processing

The batch pipeline uses **Delta Change Data Feed** between Bronze, Silver, and Gold.

CDF identifies changes since the previous successful run, while **Delta MERGE** maintains downstream tables without rebuilding the complete historical dataset.

The streaming pipeline maintains independent **Structured Streaming checkpoints** for Bronze, Silver, and Gold.

Because the project runs on Databricks Serverless compute, streaming pipelines use the **AvailableNow trigger**, providing checkpointed near-real-time micro-batch processing.

---

## Databricks Workflow

The streaming pipeline is orchestrated using **Databricks Workflows**.

![Databricks Workflow](https://github.com/user-attachments/assets/bb9aed45-ff0a-410e-807e-c83050ba53b2)

**Bronze Streaming → Silver Streaming → Gold Streaming → Dashboard Refresh**

Each task executes only after the previous task completes successfully.

---

## Live Analytics Dashboard

The final streaming Gold table powers a **Databricks AI/BI dashboard**.

![Stock Market Live Analytics Dashboard](https://github.com/user-attachments/assets/57e55d04-e2bc-440e-b13c-a9a25a61e9bd)

The dashboard provides:

- Active stocks
- Total trades
- Total volume
- Total traded value
- Average price over time
- Top stocks by traded value
- Latest stock activity

---

## Dataset

The historical dataset contains approximately **287K records across 49 NSE-listed stocks**.

It includes daily OHLCV data along with company, sector, and market information.

Pre-calculated indicators available in the source are intentionally ignored so metrics such as returns, moving averages, and volatility are calculated directly using Spark.

---

## Key Concepts Demonstrated

- Medallion architecture
- Batch and streaming pipelines
- Unity Catalog Volumes
- Databricks Auto Loader
- Delta Lake
- Change Data Feed
- Delta MERGE
- Incremental processing
- PySpark window functions
- GCP Pub/Sub integration
- Spark Structured Streaming
- Event-time watermarking
- Deduplication
- Checkpointing
- Windowed aggregations
- Databricks Workflows
- Databricks AI/BI dashboards

---

## Summary

This project demonstrates how **GCP provides cloud storage and event ingestion while Databricks acts as the central Lakehouse platform for transformation, incremental processing, streaming analytics, orchestration, and consumption**.

**Batch:**  
GCS → Auto Loader → Bronze → Silver → Gold

**Streaming:**  
Python → Pub/Sub → Bronze → Silver → 5-minute Gold → Dashboard
```
