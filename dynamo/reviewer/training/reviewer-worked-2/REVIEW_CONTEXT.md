# Review Context — reviewer-worked-2

You are reviewing a **real Terminal-Bench 2 task submission**. The complete task is in
the `task/` directory of this bundle:

    task/instruction.md      the prompt handed to the agent
    task/task.toml           metadata + difficulty/solution/verification explanations
    task/environment/        the Docker image + input data the agent gets
    task/solution/           the author's reference (oracle) solution
    task/tests/              the verifier that decides pass/fail

Review the task as you would on the platform, then decide **Accept / Revise / Reject**
and write actionable feedback. Base your decision on the task files themselves.

- **Category:** regulated_knowledge_work_and_business_operations / finance_and_quantitative_workflows
- **Recorded pass@8 (reference model):** 0

## Author's task proposal (as approved on the platform)

Category: {{attribute:Category}}
Sub-Category: {{attribute:Sub-Category}}    

**Category: Software Engineering Sub-Category: Debugging &amp; Root Cause Analysis**  

**1. Why is this task genuinely difficult?**

A senior Magento 2 backend engineer would perform this work. The task involves diagnosing and fixing a deliberately seeded stock double-decrement bug in a Magento 2.4.5 environment where `lockProductsStock()` has been removed from `StockManagement::registerProductsSold()` **and** a second seeded defect has been introduced: the `StockItemRepository::save()` method's transaction wrapper has been replaced with a bare `$this->resource->save($stockItem)` call, meaning a naively restored lock would acquire outside any transaction and be immediately released before the UPDATE fires. A solver who simply restores `lockProductsStock()` without also restoring the transaction boundary will pass the lock string check but fail the harness — the race still fires.

This two-layer defect is not recoverable by looking up public Magento 2.4.5 source alone: the transaction boundary change is subtle, requires reading two cooperating methods together, and will not be obvious from `git diff` on a single file.

MSI is disabled via `config.php`, so `cataloginventory_stock_item` is the sole authoritative stock table. Two concurrent `PlaceOrder` requests on a product with `qty = 1` and `backorders = 0` both succeed, leaving `qty = -1`.

Key pitfalls: assuming restoring `lockProductsStock()` alone is sufficient; not recognizing the transaction boundary defect in `save()`; assuming `checkQuoteItemQty` protects the decrement (it runs pre-lock); adding a lock without re-validating `qty` under it (so the second order is never rejected); writing a degenerate fix that flips backorders ON or disables stock management entirely.

**2. Intended solution approach**

The agent must:

1. Confirm MSI is disabled via `config.php`; establish `cataloginventory_stock_item` as the sole truth table.
2. Trace `StockManagement::registerProductsSold()` — find `lockProductsStock()` is absent.
3. Trace `StockItemRepository::save()` — find the transaction wrapper (`$connection->beginTransaction()` / `commit()` / `rollBack()`) has been replaced with a bare `$this->resource->save()`, meaning any lock acquired in step 2 is not held through the UPDATE.
4. Produce a fix (preference, plugin, or core patch — any valid Magento approach) that:
  - Restores `lockProductsStock()` (or equivalent `SELECT ... FOR UPDATE` / `forUpdate(true)`) inside `registerProductsSold()`.
  - Restores the transaction wrapper in `StockItemRepository::save()` so the lock is held through the UPDATE.
  - Re-reads and re-validates `qty` under the lock, throwing an out-of-stock exception if `qty < qty_requested`. This is required: `checkQuoteItemQty` ran pre-lock and does not protect the decrement.
5. Confirm single-order checkout still decrements `qty` to 0 (regression).

A qualified Magento 2 engineer would need roughly 2–4 hours.

**3. Verification — deterministic, authoritative, bypass-resistant**

**Reproduction harness (deterministic):**  
Two PHP CLI processes are synchronized via a named POSIX semaphore injected through a test shim positioned immediately before the stock UPDATE fires. The race fires **100% of the time** pre-fix. The shim is neutralized for post-fix regression runs. The harness itself validates both the lock and the transaction boundary: it instruments `$connection->commit()` to assert the lock-acquiring SELECT occurred within the same transaction as the UPDATE; a lock-outside-transaction fix is caught here even if DB state looks correct on a low-concurrency single run.

**Agent deliverables:**

- `fix.patch`
- `answer.json`:

json

```json
{
  "root_cause_class_1": "Magento\\CatalogInventory\\Model\\StockManagement",
  "root_cause_method_1": "registerProductsSold",
  "root_cause_class_2": "Magento\\CatalogInventory\\Model\\ResourceModel\\Stock\\Item",
  "root_cause_method_2": "save",
  "fix_strategy": "<one sentence>"
}
```

**Verifier checks (all authored and held by the verifier):**

CheckAssertionPass conditionStock never negative`SELECT qty FROM cataloginventory_stock_item WHERE product_id = ?>= 0`Exactly one order`SELECT COUNT(*) FROM sales_order WHERE status IN ('pending','processing')= 1`Second request rejected`SELECT COUNT(*) FROM sales_order= 1` total, OR second row has `status = 'canceled'`RegressionSingle-order checkout post-fix; `SELECT qty= 0`Root cause fields`answer.json` fields match accepted symbols (see below)Normalized exact matchRow lock present`fix.patch` contains at least one of: `FOR UPDATE` (case-insensitive), `forUpdate(`, `lockProductsStock`String matchTransaction boundary restored`fix.patch` contains `beginTransaction` or `$connection->beginTransaction`String matchNon-degenerate: no backorder flip`fix.patch` does **not** contain `setBackorders(` with a non-zero argument, or `BACKORDERS_YES`Targeted string matchNon-degenerate: no stock-management disable`fix.patch` does **not** contain `setManageStock(false)` or `LOCK TABLES`String matchHarness transaction-boundary checkInstrumented `commit()` confirms lock SELECT and UPDATE share a transactionHarness assertion

**Root-cause field matching** (normalized, case-insensitive on class separator style):

- `root_cause_class_1`: accepts `Magento\CatalogInventory\Model\StockManagement`
- `root_cause_method_1`: accepts `registerProductsSold`
- `root_cause_class_2`: accepts `Magento\CatalogInventory\Model\ResourceModel\Stock\Item` or `Magento\CatalogInventory\Model\ResourceModel\StockItem`
- `root_cause_method_2`: accepts `save`

**Why row-locking is required over optimistic locking:** Optimistic locking (version-check + retry) and unique-constraint approaches are explicitly out of scope. The task models the specific Magento architecture where pessimistic row-locking is the correct and idiomatic serialization mechanism. DB-state outcome alone is insufficient as an acceptance criterion because an agent could serialize via `LOCK TABLES` (a degenerate table-level lock affecting unrelated SKUs) and pass DB assertions; the row-lock string check combined with the transaction-boundary check and the `LOCK TABLES` exclusion together rule out degenerate serialization while accepting all idiomatic pessimistic row-lock forms.

**4. Category justification**

Software Engineering / Debugging &amp; Root Cause Analysis. The core challenge is diagnosing two cooperating seeded defects in a realistic Magento 2.4.5 codebase — requiring DB locking semantics, transaction boundary reasoning, Magento framework internals tracing, and correct re-validation-under-lock implementation. No new features are built; the value is correct diagnosis and a non-degenerate repair verified by deterministic harness output, DB state, and structured answer fields.
