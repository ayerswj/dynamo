# Access-Log Report

The file `/app/access.log` contains an Apache-style access log. Parse it and produce a JSON summary report at `/app/report.json`.

## Success Criteria

1. The report is written to `/app/report.json` and contains valid JSON.
2. The key `total_requests` is an integer equal to the total number of log entries.
3. The key `unique_ips` is an integer equal to the number of distinct client IP addresses.
4. The key `top_path` is a string equal to the request path that appears most often.
