# API Reference

## Overview

The Multi-Cloud Disaster Recovery Platform provides a comprehensive RESTful API for managing disaster recovery policies, monitoring system health, and executing operational tasks. This document describes the available endpoints, request/response formats, authentication requirements, and error handling.

## Base URL

```
https://api.dr-platform.example.com/v1
```

All API endpoints are relative to this base URL. The API version is indicated in the path (`/v1`).

## Authentication

The API uses token-based authentication. All requests must include a valid JWT token in the Authorization header:

```
Authorization: Bearer <jwt-token>
```

Tokens can be obtained via the authentication endpoint and have a configurable expiration time (typically 1 hour).

### Obtaining an Authentication Token

```
POST /auth/login
```

**Request Body:**
```json
{
  "username": "string",
  "password": "string",
  "totp_code": "string"  // Optional, required if MFA is enabled
}
```

**Response:**
```json
{
  "access_token": "string",
  "token_type": "Bearer",
  "expires_in": 3600,
  "refresh_token": "string"
}
```

### Refreshing an Access Token

```
POST /auth/refresh
```

**Request Body:**
```json
{
  "refresh_token": "string"
}
```

**Response:**
```json
{
  "access_token": "string",
  "token_type": "Bearer",
  "expires_in": 3600
}
```

## Common Parameters

### Pagination
Many list endpoints support pagination using these query parameters:

- `page`: Page number (default: 1)
- `per_page`: Items per page (default: 50, max: 100)

**Response Headers:**
- `X-Total-Count`: Total number of items
- `X-Page-Count`: Total number of pages
- `X-Current-Page`: Current page number
- `X-Per-Page`: Items per page

### Filtering
List endpoints may support filtering using query parameters. Filter syntax varies by endpoint but generally follows:
- `field=value`: Exact match
- `field_min=value`: Minimum value (for numeric/date fields)
- `field_max=value`: Maximum value (for numeric/date fields)
- `field_contains=value`: Substring match (for string fields)

### Sorting
Some endpoints support sorting using:
- `sort_by`: Field to sort by
- `sort_order`: `asc` or `desc` (default: asc)

## Response Format

All API responses follow a consistent structure:

### Success Response
```json
{
  "success": true,
  "data": { /* Resource-specific data */ },
  "meta": { /* Optional metadata */ }
}
```

### Error Response
```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable error message",
    "details": { /* Optional additional details */ }
  }
}
```

## Status Codes

- `200`: OK - Request succeeded
- `201`: Created - Resource successfully created
- `202`: Accepted - Request accepted for processing
- `204`: No Content - Request succeeded but no content to return
- `400`: Bad Request - Invalid request parameters
- `401`: Unauthorized - Missing or invalid authentication
- `403`: Forbidden - Authenticated but insufficient permissions
- `404`: Not Found - Requested resource does not exist
- `409`: Conflict - Request conflicts with current state
- `422`: Unprocessable Entity - Validation failed
- `429`: Too Many Requests - Rate limit exceeded
- `500`: Internal Server Error - Unexpected server error
- `503`: Service Unavailable - Service temporarily unavailable

## Rate Limiting

The API implements rate limiting to prevent abuse:
- Default limit: 100 requests per minute per IP
- Authenticated users may have higher limits
- Rate limit headers are included in responses:
  - `X-RateLimit-Limit`: Request limit for the current window
  - `X-RateLimit-Remaining`: Requests remaining in current window
  - `X-RateLimit-Reset`: Seconds until rate limit resets

When rate limit is exceeded, a `429 Too Many Requests` response is returned.

## Endpoints

### Authentication

#### Login
```
POST /auth/login
```
Authenticate user and obtain access token.

**Request Body:**
```json
{
  "username": "string",
  "password": "string",
  "totp_code": "string"  // Optional, required if MFA is enabled
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "access_token": "string",
    "token_type": "Bearar",
    "expires_in": 3600,
    "refresh_token": "string"
  }
}
```

#### Refresh Token
```
POST /auth/refresh
```
Refresh an expired access token using a refresh token.

**Request Body:**
```json
{
  "refresh_token": "string"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "access_token": "string",
    "token_type": "Bearer",
    "expires_in": 3600
  }
}
```

#### Logout
```
POST /auth/logout
```
Invalidate the current access token.

**Headers:**
- `Authorization: Bearer <access_token>`

**Response:**
```json
{
  "success": true,
  "data": null
}
```

### Health Check

#### Get System Health
```
GET /health
```
Check the overall health status of the platform.

**Response:**
```json
{
  "success": true,
  "data": {
    "status": "healthy|degraded|unhealthy",
    "timestamp": "ISO 8601 timestamp",
    "version": "string",
    "components": {
      "database": "healthy|degraded|unhealthy",
      "cache": "healthy|degraded|unhealthy",
      "message_queue": "healthy|degraded|unhealthy",
      "aws_connectivity": "healthy|degraded|unhealthy",
      "azure_connectivity": "healthy|degraded|unhealthy"
    }
  }
}
```

### DR Policies

#### List Policies
```
GET /policies
```
List all disaster recovery policies.

**Query Parameters:**
- `application_name`: Filter by application name (partial match)
- `primary_region`: Filter by primary region
- `secondary_region`: Filter by secondary region
- `active`: Filter by active status (true/false)
- `page`: Page number (default: 1)
- `per_page`: Items per page (default: 50)

**Response:**
```json
{
  "success": true,
  "data": {
    "policies": [
      {
        "id": "string (uuid)",
        "application_name": "string",
        "primary_region": "string",
        "secondary_region": "string",
        "rpo_minutes": "integer",
        "rto_minutes": "integer",
        "failure_threshold": "integer",
        "evaluation_window_minutes": "integer",
        "active": "boolean",
        "created_at": "ISO 8601 timestamp",
        "updated_at": "ISO 8601 timestamp"
      }
    ],
    "pagination": {
      "page": "integer",
      "per_page": "integer",
      "total_count": "integer",
      "total_pages": "integer"
    }
  }
}
```

#### Get Policy
```
GET /policies/{policyId}
```
Get a specific disaster recovery policy.

**Path Parameters:**
- `policyId`: UUID of the policy

**Response:**
```json
{
  "success": true,
  "data": {
    "id": "string (uuid)",
    "application_name": "string",
    "primary_region": "string",
    "secondary_region": "string",
    "rpo_minutes": "integer",
    "rto_minutes": "integer",
    "failure_threshold": "integer",
    "evaluation_window_minutes": "integer",
    "active": "boolean",
    "created_at": "ISO 8601 timestamp",
    "updated_at": "ISO 8601 timestamp"
  }
}
```

#### Create Policy
```
POST /policies
```
Create a new disaster recovery policy.

**Request Body:**
```json
{
  "application_name": "string (required)",
  "primary_region": "string (required)",
  "secondary_region": "string (required)",
  "rpo_minutes": "integer (required, > 0)",
  "rto_minutes": "integer (required, > 0)",
  "failure_threshold": "integer (required, >= 1)",
  "evaluation_window_minutes": "integer (required, > 0)",
  "active": "boolean (optional, default: true)"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "id": "string (uuid)",
    "application_name": "string",
    "primary_region": "string",
    "secondary_region": "string",
    "rpo_minutes": "integer",
    "rto_minutes": "integer",
    "failure_threshold": "integer",
    "evaluation_window_minutes": "integer",
    "active": "boolean",
    "created_at": "ISO 8601 timestamp",
    "updated_at": "ISO 8601 timestamp"
  }
}
```

#### Update Policy
```
PUT /policies/{policyId}
```
Update an existing disaster recovery policy.

**Path Parameters:**
- `policyId`: UUID of the policy

**Request Body:**
```json
{
  "application_name": "string (optional)",
  "primary_region": "string (optional)",
  "secondary_region": "string (optional)",
  "rpo_minutes": "integer (optional, > 0)",
  "rto_minutes": "integer (optional, > 0)",
  "failure_threshold": "integer (optional, >= 1)",
  "evaluation_window_minutes": "integer (optional, > 0)",
  "active": "boolean (optional)"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "id": "string (uuid)",
    "application_name": "string",
    "primary_region": "string",
    "secondary_region": "string",
    "rpo_minutes": "integer",
    "rto_minutes": "integer",
    "failure_threshold": "integer",
    "e": "string (uuid)",
    "application_name": "string",
    "primary_region": "string",
    "secondary_region": "string",
    "rpo_minutes": "integer",
    "rto_minutes": "integer",
    "failure_threshold": "integer",
    "evaluation_window_minutes": "integer",
    "active": "boolean",
    "created_at": "ISO 8601 timestamp",
    "updated_at": "ISO 8601 timestamp"
  }
}
```

#### Delete Policy
```
DELETE /policies/{policyId}
```
Delete a disaster recovery policy.

**Path Parameters:**
- `policyId`: UUID of the policy

**Response:**
```json
{
  "success": true,
  "data": null
}
```

#### Trigger Failover
```
POST /policies/{policyId}/failover
```
Trigger a manual failover for a policy.

**Path Parameters:**
- `policyId`: UUID of the policy

**Request Body:**
```json
{
  "trigger_reason": "string (required)",
  "triggered_by": "string (required, enum: [\"MANUAL\", \"AUTOMATED_TEST\"])"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "id": "string (uuid)",
    "policy_id": "string (uuid)",
    "trigger_reason": "string",
    "start_time": "ISO 8601 timestamp",
    "end_time": "ISO 8601 timestamp (nullable)",
    "status": "string (enum: [\"IN_PROGRESS\", \"COMPLETED\", \"FAILED\", \"ROLLED_BACK\"])",
    "triggered_by": "string",
    "created_at": "ISO 8601 timestamp"
  }
}
```

#### Trigger Failback
```
POST /policies/{policyId}/failback
```
Trigger a manual failback for a policy.

**Path Parameters:**
- `policyId`: UUID of the policy

**Request Body:**
```json
{
  "trigger_reason": "string (required)",
  "triggered_by": "string (required, enum: [\"MANUAL\", \"AUTOMATED_TEST\"])"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "id": "string (uuid)",
    "policy_id": "string (uuid)",
    "trigger_reason": "string",
    "start_time": "ISO 8601 timestamp",
    "end_time": "ISO 8601 timestamp (nullable)",
    "status": "string (enum: [\"IN_PROGRESS\", \"COMPLETED\", \"FAILED\", \"ROLLED_BACK\"])",
    "triggered_by": "string",
    "created_at": "ISO 8601 timestamp"
  }
}
```

#### Get Policy Status
```
GET /policies/{policyId}/status
```
Get the current status of a disaster recovery policy.

**Path Parameters:**
- `policyId`: UUID of the policy

**Response:**
```json
{
  "success": true,
  "data": {
    "policy_id": "string (uuid)",
    "status": "string (enum: [\"PRIMARY_ACTIVE\", \"SECONDARY_ACTIVE\", \"FAILOVER_IN_PROGRESS\", \"FAILBACK_IN_PROGRESS\", \"UNKNOWN\"]),
    "primary_health": "string (enum: [\"HEALTHY\", \"DEGRADED\", \"UNHEALTHY\", \"UNKNOWN\"]),
    "secondary_health": "string (enum: [\"HEALTHY\", \"DEGRADED\", \"UNHEALTHY\", \"UNKNOWN\"]),
    "replication_lag_seconds": "integer (nullable)",
    "last_failover": "ISO 8601 timestamp (nullable)",
    "last_failback": "ISO 8601 timestamp (nullable)",
    "next_evaluation": "ISO 8601 timestamp",
    "active_alerts": [
      {
        "id": "string (uuid)",
        "type": "string",
        "severity": "string (enum: [\"INFO\", \"WARNING\", \"CRITICAL\"])",
        "message": "string",
        "timestamp": "ISO 8601 timestamp"
      }
    ]
  }
}
```

#### Get Policy History
```
GET /policies/{policyId}/history
```
Get the failover/failback history for a policy.

**Path Parameters:**
- `policyId`: UUID of the policy

**Query Parameters:**
- `start_date`: ISO 8601 timestamp (filter events after this date)
- `end_date`: ISO 8601 timestamp (filter events before this date)
- `event_type`: Filter by event type (failover/failback)
- `status`: Filter by status
- `page`: Page number (default: 1)
- `per_page`: Items per page (default: 50)

**Response:**
```json
{
  "success": true,
  "data": {
    "events": [
      {
        "id": "string (uuid)",
        "policy_id": "string (uuid)",
        "event_type": "string (enum: [\"FAILOVER\", \"FAILBACK\"])",
        "trigger_reason": "string",
        "start_time": "ISO 8601 timestamp",
        "end_time": "ISO 8601 timestamp (nullable)",
        "status": "string (enum: [\"IN_PROGRESS\", \"COMPLETED\", \"FAILED\", \"ROLLED_BACK\"])",
        "triggered_by": "string (enum: [\"MANUAL\", \"AUTOMATIC\", \"AUTOMATED_TEST\"])",
        "created_at": "ISO 8601 timestamp"
      }
    ],
    "pagination": {
      "page": "integer",
      "per_page": "integer",
      "total_count": "integer",
      "total_pages": "integer"
    }
  }
}
```

### Health Checks

#### Submit Health Check Result
```
POST /health-checks
```
Submit a custom health check result for a resource.

**Request Body:**
```json
{
  "policy_id": "string (uuid, required)",
  "resource_type": "string (required)",
  "resource_id": "string (required)",
  "check_type": "string (required, enum: [\"HEALTH_CHECK\", \"LATENCY\", \"THROUGHPUT\", \"ERROR_RATE\"])",
  "status": "string (required, enum: [\"HEALTHY\", \"UNHEALTHY\", \"DEGRADED\"]),
  "response_time_ms": "integer (optional, required for LATENCY check_type)",
  "metadata": "object (optional)"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "id": "string (uuid)",
    "policy_id": "string (uuid)",
    "resource_type": "string",
    "resource_id": "string",
    "check_type": "string",
    "status": "string",
    "response_time_ms": "integer (nullable)",
    "timestamp": "ISO 8601 timestamp",
    "metadata": "object (nullable)"
  }
}
```

#### Get Health Checks
```
GET /health-checks
```
Get health check results for resources.

**Query Parameters:**
- `policy_id`: Filter by policy ID
- `resource_type`: Filter by resource type
- `resource_id`: Filter by resource ID
- `check_type`: Filter by check type
- `status`: Filter by status
- `start_time`: ISO 8601 timestamp (filter results after this time)
- `end_time`: ISO 8601 timestamp (filter results before this time)
- `page`: Page number (default: 1)
- `per_page`: Items per page (default: 100)

**Response:**
```json
{
  "success": true,
  "data": {
    "health_checks": [
      {
        "id": "string (uuid)",
        "policy_id": "string (uuid)",
        "resource_type": "string",
        "resource_id": "string",
        "check_type": "string",
        "status": "string",
        "response_time_ms": "integer (nullable)",
        "timestamp": "ISO 8601 timestamp",
        "metadata": "object (nullable)"
      }
    ],
    "pagination": {
      "page": "integer",
      "per_page": "integer",
      "total_count": "integer",
      "total_pages": "integer"
    }
  }
}
```

### Metrics

#### Get Metrics
```
GET /metrics
```
Get Prometheus-formatted metrics for monitoring systems.

**Response:**
```
# HELP dr_policy_count Total number of DR policies
# TYPE dr_policy_count gauge
dr_policy_count 5
# HELP dr_active_policies Number of active DR policies
# TYPE dr_active_policies gauge
dr_active_policies 3
# HELP dr_failover_total Total number of failovers initiated
# TYPE dr_failover_total counter
dr_failover_total 12
# HELP dr_failover_duration_seconds Duration of failover operations
# TYPE dr_failover_duration_seconds histogram
dr_failover_duration_seconds_bucket{le="0.5"} 0
dr_failover_duration_seconds_bucket{le="1"} 2
dr_failover_duration_seconds_bucket{le="2.5"} 5
dr_failover_duration_seconds_bucket{le="5"} 9
dr_failover_duration_seconds_bucket{le="10"} 11
dr_failover_duration_seconds_bucket<le name="&#34;+Inf&#34;} 12&#xA;dr_failover_duration_seconds_sum 34.5&#xA;dr_failover_duration_seconds_count 12&#xA;# HELP dr_replication_lag_seconds Current replication lag in seconds&#xA;# TYPE dr_replication_lag_seconds gauge&#xA;dr_replication_lag_seconds 1.2&#xA;# HELP dr_api_requests_total Total API requests&#xA;# TYPE dr_api_requests_total counter&#xA;dr_api_requests_total{method=&#34;GET&#34;,endpoint=&#34;/policies&#34;,status=&#34;200&#34;} 150&#xA;# HELP dr_api_request_duration_seconds API request duration&#xA;# TYPE dr_api_request_duration_seconds histogram&#xA;dr_api_request_duration_seconds_bucket{le=&#34;0.05&#34;} 50&#xA;dr_api_request_duration_seconds_bucket{le=&#34;0.1&#34;} 100&#xA;dr_api_request_duration_seconds_bucket{le=&#34;0.25&#34;} 130&#xA;dr_api_request_duration_seconds_bucket{le=&#34;0.5&#34;} 145&#xA;dr_api_request_duration_seconds_bucket{le=&#34;1&#34;} 148&#xA;dr_api_request_duration_seconds_bucket{le=&#34;2.5&#34;} 149&#xA;dr_api_request_duration_seconds_bucket{le=&#34;5&#34;} 150&#xA;dr_api_request_duration_seconds_bucket&lt;le=&#34;+Inf&#34;} 150&#xA;dr_api_request_duration_seconds_sum 42.3&#xA;dr_api_request_duration_seconds_count 150&#xA;```&#xA;&#xA;### Get Metrics for Specific Policy&#xA;```&#xA;GET /metrics/policies/{policyId}&#xA;```&#xA;Get Prometheus-formatted metrics for a specific policy.&#xA;&#xA;**Path Parameters:**&#xA;- `policyId`: UUID of the policy&#xA;&#xA;**Response:** Same format as `/metrics` but filtered to the specific policy.&#xA;&#xA;## Error Responses&#xA;&#xA;### Validation Errors (422)&#xA;```json{&#xA;  &#34;success&#34;: false,&#xA;  &#34;error&#34;: {&#xA;    &#34;code&#34;: &#34;VALIDATION_ERROR&#34;,&#xA;    &#34;message&#34;: &#34;Input validation failed&#34;,&#xA;    &#34;details&#34;: {&#xA;      &#34;field_errors&#34;: [&#xA;        {&#xA;          &#34;field&#34;: &#34;field_name&#34;,&#xA;          &#34;message&#34;: &#34;Error description&#34;,&#xA;          &#34;rejected_value&#34;: &#34;value_that_failed_validation&#34;&#xA;        }&#xA;      ]&#xA;    }&#xA;  }&#xA;}&#xA;```&#xA;&#xA;### Authentication Errors (401)&#xA;```json&#xA;{&#xA;  &#34;success&#34;: false,&#xA;  &#34;error&#34;: {&#xA;    &#34;code&#34;: &#34;UNAUTHORIZED&#34;,&#xA;    &#34;message&#34;: &#34;Authentication required&#34;,&#xA;    &#34;details&#34;: null&#xA;  }&#xA;}&#xA;```&#xA;&#xA;### Authorization Errors (403)&#xA;```json&#xA;{&#xA;  &#34;success&#34;: false,&#xA;  &#34;error&#34;: {&#xA;    &#34;code&#34;: &#34;FORBIDDEN&#34;,&#xA;    &#34;message&#34;: &#34;Insufficient permissions&#34;,&#xA;    &#34;details&#34;: {&#xA;      &#34;required_permission&#34;: &#34;permission_name&#34;,&#xA;      &#34;user_permissions&#34;: [&#34;permission1&#34;, &#34;permission2&#34;]&#xA;    }&#xA;  }&#xA;}&#xA;```&#xA;&#xA;### Resource Not Found (404)&#xA;```json&#xA;{&#xA;  &#34;success&#34;: false,&#xA;    &#34;error&#34;: {&#xA;      &#34;code&#34;: &#34;RESOURCE_NOT_FOUND&#34;,&#xA;      &#34;message&#34;: &#34;Resource not found&#34;,&#xA;      &#34;details&#34;: {&#xA;        &#34;resource_type&#34;: &#34;Policy&#34;,&#xA;        &#34;resource_id&#34;: &#34;policy-uuid-here&#34;&#xA;      }&#xA;    }&#xA;  }&#xA;}&#xA;```&#xA;&#xA;### Rate Limit Exceeded (429)&#xA;```json&#xA;{&#xA;  &#34;success&#34;: false,&#xA;  &#34;error&#34;: {&#xA;    &#34;code&#34;: &#34;RATE_LIMIT_EXCEEDED&#34;,&#xA;    &#34;message&#34;: &#34;Rate limit exceeded&#34;,&#xA;    &#34;details&#34;: {&#xA;      &#34;limit&#34;: &#34;100&#34;,&#xA;      &#34;remaining&#34;: &#34;0&#34;,&#xA;      &#34;reset&#34;: &#34;45&#34;&#xA;    }&#xA;  }&#xA;}&#xA;```&#xA;&#xA;### Internal Server Error (500)&#xA;```json&#xA;{&#xA;  &#34;success&#34;: false,&#xA;  &#34;error&#34;: {&#xA;    &#34;code&#34;: &#34;INTERNAL_ERROR&#34;,&#xA;    &#34;message&#34;: &#34;An unexpected error occurred&#34;,&#xA;    &#34;details&#34;: {&#xA;      &#34;request_id&#34;: &#34;request-uuid-for-tracing&#34;,&#xA;      &#34;timestamp&#34;: &#34;ISO 8601 timestamp&#34;&#xA;    }&#xA;  }&#xA;}&#xA;```&#xA;&#xA;## Data Types&#xA;&#xA;### UUID&#xA;A universally unique identifier in string format: `&#34;xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx&#34;`&#xA;&#xA;### Timestamp&#xA;ISO 8601 formatted datetime string: `&#34;YYYY-MM-DDTHH:MM:SS.sssZ&#34;`&#xA;&#xA;### Boolean&#xA;JSON boolean: `true` or `false`&#xA;&#xA;### Integer&#xA;JSON number without fractional part: `42`&#xA;&#xA;### String&#xA;JSON string: `&#34;example text&#34;`&#xA;&#xA;### Object&#xA;JSON object: `{&#34;key&#34;: &#34;value&#34;}`&#xA;&#xA;### Array&#xA;JSON array: `[&#34;item1&#34;, &#34;item2&#34;]`&#xA;&#xA;## Enumerated Values&#xA;&#xA;### Policy Status&#xA;- `PRIMARY_ACTIVE`: Primary region is actively serving traffic&#xA;- `SECONDARY_ACTIVE`: Secondary region is actively serving traffic (failover active)&#xA;- `FAILOVER_IN_PROGRESS`: Failover operation is currently executing&#xA;- `FAILBACK_IN_PROGRESS`: Failback operation is currently executing&#xA;- `UNKNOWN`: Status cannot be determined&#xA;&#xA;### Resource Health&#xA;- `HEALTHY`: Resource is operating normally&#xA;- `DEGRADED`: Resource is experiencing reduced performance or functionality&#xA;- `UNHEALTHY`: Resource is not functioning correctly&#xA;- `UNKNOWN`: Health status cannot be determined&#xA;&#xA;### Operation Status&#xA;- `IN_PROGRESS`: Operation is currently executing&#xA;- `COMPLETED`: Operation completed successfully&#xA;- `FAILED`: Operation failed&#xA;- `ROLLED_BACK`: Operation was rolled back to previous state&#xA;&#xA;### Trigger Type&#xA;- `MANUAL`: Operation triggered by human operator&#xA;- `AUTOMATIC`: Operation triggered by automated system based on policies&#xA;- `AUTOMATED_TEST`: Operation triggered as part of a test procedure&#xA;&#xA;### Check Types&#xA;- `HEALTH_CHECK`: Basic health/status check&#xA;- `LATENCY`: Response time measurement&#xA;- `THROUGHPUT`: Requests per second measurement&#xA;- `ERROR_RATE`: Percentage of failed requests&#xA;&#xA;### Health Check Status&#xA;- `HEALTHY`: Check passed&#xA;- `UNHEALTHY`: Check failed&#xA;- `DEGRADED`: Check partially failed or showing warning signs&#xA;&#xA;## Examples&#xA;&#xA;### Creating a DR Policy&#xA;**Request:**&#xA;```&#xA;POST /policies&#xA;Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...&#xA;Content-Type: application/json&#xA;&#xA;{&#xA;  &#34;application_name&#34;: &#34;customer-portal&#34;,&#xA;  &#34;primary_region&#34;: &#34;us-east-1&#34;,&#xA;  &#34;secondary_region&#34;: &#34;eastus&#34;,&#xA;  &#34;rpo_minutes&#34;: 15,&#xA;  &#34;rto_minutes&#34;: 30,&#xA;  &#34;failure_threshold&#34;: 3,&#xA;  &#34;evaluation_window_minutes&#34;: 5&#xA;}&#xA;```&#xA;&#xA;**Response:**&#xA;```json&#xA;{&#xA;  &#34;success&#34;: true,&#xA;  &#34;data&#34;: {&#xA;    &#34;id&#34;: &#34;550e8400-e29b-41d4-a716-446655440000&#34;,&#xA;    &#34;application_name&#34;: &#34;customer-portal&#34;,&#xA;    &#34;primary_region&#34;: &#34;us-east-1&#34;,&#xA;    &#34;secondary_region&#34;: &#34;eastus&#34;,&#xA;    &#34;rpo_minutes&#34;: 15,&#xA;    &#34;rto_minutes&#34;: 30,&#xA;    &#34;failure_threshold&#34;: 3,&#xA;    &#34;evaluation_window_minutes&#34;: 5,&#xA;    &#34;active&#34;: true,&#xA;    &#34;created_at&#34;: &#34;2026-07-22T10:00:00Z&#34;,&#xA;    &#34;updated_at&#34;: &#34;2026-07-22T10:00:00Z&#34;&#xA;  }&#xA;}&#xA;```&#xA;&#xA;### Triggering a Failover&#xA;**Request:**&#xA;```&#xA;POST /policies/550e8400-e29b-41d4-a716-446655440000/failover&#xA;Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...&#xA;Content-Type: application/json&#xA;&#xA;{&#xA;  &#34;trigger_reason&#34;: &#34;Primary region experiencing network partition&#34;,&#xA;  &#34;triggered_by&#34;: &#34;MANUAL&#34;&#xA;}&#xA;```&#xA;&#xA;**Response:**&#xA;```json&#xA;{&#xA;  &#34;success&#34;: true,&#xA;  &#34;data&#34;: {&#xA;    &#34;id&#34;: &#34;660e8400-e29b-41d4-a716-446655440001&#34;,&#xA;    &#34;policy_id&#34;: &#34;550e8400-e29b-41d4-a716-446655440000&#34;,&#xA;    &#34;trigger_reason&#34;: &#34;Primary region experiencing network partition&#34;,&#xA;    &#34;start_time&#34;: &#34;2026-07-22T10:05:00Z&#34;,&#xA;    &#34;end_time&#34;: null,&#xA;    &#34;status&#34;: &#34;IN_PROGRESS&#34;,&#xA;    &#34;triggered_by&#34;: &#34;MANUAL&#34;,&#xA;    &#34;created_at&#34;: &#34;2026-07-22T10:05:00Z&#34;&#xA;  }&#xA;}&#xA;```&#xA;&#xA;### Checking Policy Status&#xA;**Request:**&#xA;```&#xA;GET /policies/550e8400-e29b-41d4-a716-446655440000/status&#xA;Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...&#xA;```&#xA;&#xA;**Response:**&#xA;```json&#xA;{&#xA;  &#34;success&#34;: true,&#xA;  &#34;data&#34;: {&#xA;    &#34;policy_id&#34;: &#34;550e8400-e29b-41d4-a716-446655440000&#34;,&#xA;    &#34;status&#34;: &#34;SECONDARY_ACTIVE&#34;,&#xA;    &#34;primary_health&#34;: &#34;UNHEALTHY&#34;,&#xA;    &#34;secondary_health&#34;: &#34;HEALTHY&#34;,&#xA;    &#34;replication_lag_seconds&#34;: 2,&#xA;    &#34;last_failover&#34;: &#34;2026-07-22T10:05:00Z&#34;,&#xA;    &#34;last_failback&#34;: null,&#xA;    &#34;next_evaluation&#34;: &#34;2026-07-22T10:10:00Z&#34;,&#xA;    &#34;active_alerts&#34;: [&#xA;      {&#xA;        &#34;id&#34;: &#34;770e8400-e29b-41d4-a716-446655440002&#34;,&#xA;        &#34;type&#34;: &#34;FAILOVER_INITIATED&#34;,&#xA;        &#34;severity&#34;: &#34;CRITICAL&#34;,&#xA;        &#34;message&#34;: &#34;Failover initiated for customer-portal due to primary region network partition&#34;,&#xA;        &#34;timestamp&#34;: &#34;2026-07-22T10:05:00Z&#34;&#xA;      }&#xA;    ]&#xA;  }&#xA;}&#xA;```&#xA;&#xA;## SDKs and Client Libraries&#xA;&#xA;Official client libraries are available for several programming languages:&#xA;&#xA;### Python&#xA;```bash&#xA;pip install dr-platform-client&#xA;```&#xA;&#xA;```python&#xA;from dr_platform import DRClient&#xA;&#xA;client = DRClient(api_url=&#34;https://api.dr-platform.example.com/v1&#34;, token=&#34;your-token&#34;)&#xA;policies = client.policies.list()&#xA;```&#xA;&#xA;### JavaScript/Node.js&#xA;```bash&#xA;npm install dr-platform-client&#xA;```&#xA;&#xA;```javascript&#xA;const DRClient = require(&#39;dr-platform-client&#39;);&#xA;&#xA;const client = new DRClient({&#xA;  baseUrl: &#39;https://api.dr-platform.example.com/v1&#39;,&#xA;  token: &#39;your-token&#39;&#xA;});&#xA;&#xA;client.policies.get(&#39;550e8400-e29b-41d4-a716-446655440000&#39;)&#xA;  .then(policy ="> console.log(policy))
  .catch(err => console.error(err));
```

### Java
```xml
<!-- Maven dependency -->
<dependency>
    <groupId>com.example.drplatform</groupId>
    <artifactId>dr-platform-client</artifactId>
    <version>1.0.0</version>
</dependency>
```

```java
DRClient client = new DRClient(
    "https://api.dr-platform.example.com/v1",
    "your-token"
);

Policy policy = client.getPolicyAPI().getPolicy("550e8400-e29b-41d4-a716-446655440000");
```

### Go
```bash
go get github.com/example/dr-platform-client
```

```go
client := drclient.NewClient("https://api.dr-platform.example.com/v1", "your-token")
policy, err := client.Policies.Get("550e8400-e29b-41d4-a716-446655440000")
if err != nil {
    log.Fatal(err)
}
```

## Change Log

### Version 1.0.0 (Initial Release)
- Initial API release
- Core DR policy management functionality
- Health check submission and retrieval
- Metrics endpoints
- Authentication and authorization

### Version 1.1.0
- Added pagination support to list endpoints
- Enhanced filtering capabilities
- Improved error response consistency
- Added health check metadata field

### Version 1.2.0
- Added bulk operations for policies
- Enhanced audit logging
- Added webhook notification endpoints
- Improved rate limiting headers

## Support

For API support and questions:
- **Documentation**: https://docs.dr-platform.example.com/api
- **Support Email**: api-support@dr-platform.example.com
- **Status Page**: https://status.dr-platform.example.com
- **Community Forum**: https://community.dr-platform.example.com

## Terms of Use

By using this API, you agree to the Terms of Service available at:
https://www.dr-platform.example.com/terms

## Privacy Policy

Our privacy policy is available at:
https://www.dr-platform.example.com/privacy

© 2026 Multi-Cloud Disaster Recovery Platform. All rights reserved.