# Failback Runbook

## Overview

This document provides detailed procedures for executing a failback operation from the secondary (Azure) region back to the primary (AWS) region after a disaster recovery failover has been completed and the primary region has been restored to a healthy state.

Failback is the process of returning normal operations to the original primary site after a disaster recovery failover. This runbook assumes that:
1. A failover has already been executed to the secondary region
2. The primary region has been restored and validated as healthy
3. Data synchronization from secondary to primary has been completed or is in progress
4. All prerequisites for failback have been met

## Prerequisites

Before initiating failback, ensure the following conditions are met:

### Primary Region Readiness
- [ ] All infrastructure components in the primary AWS region are operational
- [ ] All services are running and passing health checks
- [ ] Network connectivity is established and stable
- [ ] Security groups and network ACLs are correctly configured
- [ ] Load balancers are properly configured and healthy
- [ ] DNS records are ready to be updated (TTL reduced appropriately)
- [ ] Monitoring and alerting systems are operational

### Data Synchronization
- [ ] All data changes made in the secondary region during failover have been replicated to the primary region
- [ ] Replication lag is within acceptable limits (typically < RPO threshold)
- [ ] Data consistency checks have passed
- [ ] No active write operations are occurring in the secondary region (or they are quiesced)
- [ ] Backup of secondary region state has been taken (for rollback capability)

### Application Readiness
- [ ] Application configuration is correct for the primary region
- [ ] All dependencies (third-party services, APIs, etc.) are accessible from primary
- [ ] Feature flags are set appropriately for primary region operation
- [ ] Caching layers are warmed or prepared for warm-up
- [ ] Connection pools are appropriately sized

### Operational Preparedness
- [ ] Stakeholders have been notified of the planned failback
- [ ] Support teams are on standby during the failback window
- [ ] Rollback plan is prepared and tested
- [ ] Communication channels are established and tested
- [ ] Monitoring dashboards are configured and visible to operations team
- [ ] Runbooks and procedures are available to all participants

## Preparation Phase

### 1. Verify Primary Region Health
Execute comprehensive health checks on all primary region components:

```bash
# Check infrastructure health
aws ec2 describe-instance-status --region us-east-1
aws rds describe-db-instances --region us-east-1
aws elbv2 describe-load-balancers --region us-east-1
aws elbv2 describe-target-groups --region us-east-1
aws elbv2 describe-target-health --target-group-arn <tg-arn> --region us-east-1

# Check application endpoints
curl -s -o /dev/null -w "%{http_code}" https://internal-api.primary.example.com/health
curl -s -o /dev/null -w "%{http_code}" https://web.primary.example.com/health

# Check database connectivity and replication
mysql -h primary-db.primary.example.com -u admin -p -e "SHOW SLAVE STATUS\G"
# or for Aurora
aws rds describe-db-instances --db-instance-identifier primary-db --region us-east-1
```

### 2. Validate Data Synchronization
Confirm that all data from the secondary region has been properly synchronized:

```bash
# Check replication lag (example for MySQL/Aurora)
mysql -h primary-db.primary.example.com -u admin -p -e "SHOW SLAVE STATUS\G" | grep Seconds_Behind_Master

# For other databases, use appropriate replication lag checking methods
# Verify data consistency through sampling
# Check that no conflicting writes occurred during failover period
```

### 3. Pre-Failback Notification
Send notifications to all stakeholders:

```bash
# Example notification template
echo "FAILBACK NOTICE: Planned failback from secondary (Azure) to primary (AWS) region for customer-portal application.
Scheduled start: [TIME]
Expected duration: [DURATION]
Impact: Brief service interruption during DNS cutover
Contact: [OPERATIONS LEAD CONTACT INFO]" | mail -s "FAILBACK NOTICE: customer-portal" stakeholders@example.com
```

### 4. Reduce DNS TTL (if not already done)
Prepare for rapid DNS switchover:

```bash
# Reduce TTL to 60 seconds for fast cutover
aws route53 change-resource-record-sets --hosted-zone-id Z3M3LMPEXAMPLE --change-batch file://reduce-ttl.json
# or Azure equivalent
az network dns record-set a update --resource-group rg-dns --zone-name example.com --name www --set ttl=60
```

Wait for the TTL to expire (typically 2x the original TTL value) before proceeding.

## Execution Phase

### 1. Quiesce Secondary Region (Optional but Recommended)
Temporarily stop accepting new traffic in the secondary region:

```bash
# Remove secondary region from load balancer (if using global LB)
# Or update application to reject new requests
# Existing connections will be allowed to complete
```

### 2. Final Data Synchronization Check
Perform one final verification that data is synchronized:

```bash
# Run consistency checks
# Verify no pending transactions in secondary
# Confirm recovery point objectives are met
```

### 3. Update DNS Records
Switch traffic from secondary to primary region:

```bash
# Update DNS to point to primary region endpoints
aws route53 change-resource-record-sets --hosted-zone-id Z3M3LMPEXAMPLE --change-batch file://failover-to-primary.json
# or Azure equivalent
az network dns record-set a add-record --resource-group rg-dns --zone-name example.com --name www --ipv4-address <PRIMARY_IP>
```

### 4. Monitor Cutover
Watch for traffic to shift to primary region:

```bash
# Monitor access logs
# Check application metrics
# Verify user traffic is flowing to primary
# Monitor error rates and latency
```

### 5. Validate Primary Region Functionality
Confirm that the primary region is correctly serving traffic:

```bash
# Run health checks against primary endpoints
# Verify application functionality
# Check database performance
# Monitor key business metrics
```

### 6. Secondary Region Cleanup
Prepare the secondary region for future use:

```bash
# Option 1: Leave secondary region in standby state (recommended)
# - Keep infrastructure running but not serving traffic
# - Maintain replication from primary to secondary
# - Regularly validate readiness

# Option 2: Deprovision secondary resources (not recommended for immediate reuse)
# - Only do this if you have a well-tested process to rapidly reprovision
# - This increases RTO for future failovers
```

## Validation Phase

### 1. Confirm Successful Failback
Verify that the failback operation completed successfully:

```bash
# Check DNS resolution points to primary
dig www.example.com

# Verify application is responding correctly
curl -s https://www.example.com/health | jq .

# Check that secondary region is not receiving traffic
# Review access logs, metrics, etc.

# Confirm monitoring shows primary as active
```

### 2. Post-Failback Verification
Perform comprehensive validation:

```bash
# Run smoke tests against primary region
# Verify all critical user journeys work
# Check database integrity and consistency
# Validate all integrations with external systems
# Confirm performance is within expected ranges
# Ensure monitoring anding
```

### 3. Update
- 
- Update failover/failback timestamps in documentation
- Record lessons learned
- Update runbooks if procedures were found to be lacking
- Document any issues encountered and their resolutions

### 4. Stakeholder Notification
Inform all relevant parties of successful failback:

```bash
# Send completion notification
echo "FAILBACK COMPLETE: Failback from secondary (Azure) to primary (AWS) region for customer-portal application completed successfully.
Start time: [START_TIME]
End time: [END_TIME]
Impact: [DESCRIBE ANY IMPACT]
Next steps: [NEXT STEPS]" | mail -s "FAILBACK COMPLETE: customer-portal" stakeholders@example.com
```

## Rollback Procedures

If issues are encountered during or after failback, be prepared to roll back to the secondary region.

### Rollback Triggers
Consider rolling back if:
- Primary region shows signs of instability after cutover
- Critical application functions are not working correctly
- Data inconsistencies are discovered
- Performance is significantly degraded
- Monitoring shows concerning trends
- Stakeholders report issues

### Rollback Procedure
1. **Assess the Issue**: Determine if the problem is isolated or systemic
2. **Reduce TTL**: If not already low, reduce DNS TTL to expedite rollback
3. **Update DNS**: Point traffic back to secondary region
4. **Monitor Cutover**: Watch for traffic shift to secondary
5. **Validate Secondary**: Confirm secondary region is functioning correctly
6. **Investigate Root Cause**: Determine why failback had to be rolled back
7. **Plan Next Steps**: Decide whether to attempt fix and retry failback or remain in secondary

### Rollback Communication
Notify stakeholders of the rollback:

```bash
echo "FAILBACK ROLLBACK: Failback from secondary (Azure) to primary (AWS) region for customer-portal application has been rolled back.
Reason: [DESCRIBE REASON FOR ROLLBACK]
Current status: Serving traffic from secondary region
Next steps: [NEXT STEPS]" | mail -s "FAILBACK ROLLBACK: customer-portal" stakeholders@example.com
```

## Post-Operation Activities

### 1. Complete Documentation
Update all relevant documentation:

- Update failover/failback timestamps in CMDB
- Record actual vs. planned durations
- Document any deviations from the plan
- Note any issues encountered and their resolutions
- Update runbooks based on lessons learned

### 2. Conduct Retrospective
Hold a post-mortem meeting to discuss:

- What went well during the failback process
- What could be improved
- Any unexpected issues encountered
- Effectiveness of communication
- Adequacy of documentation and procedures
- Training needs identified

### 3. Update Metrics and Reporting
Update operational metrics:

- Record actual failback time (RTO achieved)
- Document any data loss (RPO achieved)
- Track frequency of failover/failback events
- Monitor for any long-term impacts
- Update capacity planning based on observations

### 4. Prepare for Next Cycle
Ensure the system is ready for future events:

- Verify replication is properly configured (primary → secondary)
- Validate that secondary region remains in a ready state
- Confirm monitoring and alerting are fully operational
- Ensure backup procedures are functioning correctly
- Confirm that all documentation is current and accessible

## Troubleshooting

### Common Issues and Solutions

#### Issue: DNS Changes Not Propagating
**Symptoms**: Traffic continues to flow to old region after DNS update
**Solutions**:
- Check TTL values on DNS records
- Verify DNS propagation using multiple resolvers
- Clear local DNS cache on client systems
- Consider waiting longer for propagation
- Use direct IP access for testing if needed

#### Issue: Application Errors After Failback
**Symptoms**: Users experiencing errors or application malfunction
**Solutions**:
- Check application logs for specific error messages
- Verify configuration files are correct for primary region
- Confirm all dependencies are accessible
- Check database connectivity and permissions
- Look for hardcoded references to secondary region endpoints
- Verify feature flags are set correctly

#### Issue: Data Inconsistencies
**Symptoms**: Data missing or incorrect in primary region after failback
**Solutions**:
- Determine when and how the inconsistency occurred
- Check if writes were occurring in secondary during failback preparation
- Verify replication was properly configured and functioning
- Consider restoring from backup if inconsistency is severe
- Implement manual data correction if appropriate and authorized

#### Issue: Performance Degradation
**Symptoms**: Slower response times or reduced throughput after failback
**Solutions**:
- Check resource utilization (CPU, memory, disk, I/O) in primary region
- Look for bottlenecks in application, database, or network
- Verify auto-scaling groups are functioning correctly
- Check for connection pool exhaustion
- Review recent changes that might have impacted performance
- Consider warming up caches if they were cleared

#### Issue: Communication Failures
**Symptoms**: Unable to notify**
**Solutions**:
- Verify notification systems are operational
- Check contact information is up-to-date
- Have backup communication methods ready (phone trees, etc.)
- Document the failure for post-incident to prevent recurrence

## Appendix A: Reference Diagrams

### Normal Operation (Pre-Failover)
```
[Users] -> [DNS] -> [AWS Load Balancer] -> [AWS Application] -> [AWS Database]
                                                           ^
                                                           |
[Azure Application] <- [Azure Load Balancer] <- [DNS] <- [Users] (Standby)
```

### During Failback
```
[Users] -> [DNS] -> [Transition Period] -> [AWS Load Balancer] -> [AWS Application] -> [AWS Database]
                                                           ^                                 ^
                                                           |                                 |
[Azure Application] <- [Azure Load Balancer] <- [DNS] <- [Users] (Winding down)
```

### Post-Failback
```
[Users] -> [DNS] -> [AWS Load Balancer] -> [AWS Application] -> [AWS Database]
                                                           ^
                                                           |
[Azure Application] <- [Azure Load Balancer] <- [DNS] <- [Users] (Standby/Replica)
```

## Appendix B: Checklists

### Pre-Failback Checklist
```
[ ] Primary region infrastructure verified healthy
[ ] Primary region services all running and responsive
[ ] Network connectivity between regions validated
[ ] Data synchronization confirmed complete
[ ] Data consistency checks passed
[ ] Application configuration validated for primary
[ ] Dependencies verified accessible from primary
[ ] Stakeholders notified of upcoming failback
[ ] Support teams on standby
[ ] Rollback plan prepared and tested
[ ] Communication channels verified
[ ] Monitoring dashboards configured and visible
[ ] DNS TTL reduced appropriately (if not already)
[ ] Runbooks and procedures available to team
```

### Failback Execution Checklist
```
[ ] Secondary region quiesced (if applicable)
[ ] Final data synchronization verification completed
[ ] DNS records updated to point to primary region
[ ] Traffic cutover monitored for success
[ ] Primary region functionality validated
[ ] Secondary region prepared for future use
[ ] Post-failback validation completed
[ ] Stakeholders notified of successful failback
[ ] Documentation updated
[ ] Retrospective scheduled
```

### Post-Failback Checklist
```
[ ] Failback completion documented in all relevant systems
[ ] Actual vs. planned timelines recorded
[ ] Issues encountered and resolutions documented
[ ] Runbooks updated based on lessons learned
[ ] Metrics updated (RTO, RPO achieved, etc.)
[ ] Retrospective meeting conducted
[ ] Action items from retrospective assigned and tracked
[ ] System verified ready for future failover/failback events
[ ] Backups confirmed current and valid
[ ] Monitoring and alerting fully operational
```

## Appendix C: Contact Information

### Primary Contacts
- **Operations Lead**: [Name], [Phone], [Email]
- **Database Administrator**: [Name], [Phone], [Email]
- **Application Support**: [Name], [Phone], [Email]
- **Network Engineer**: [Name], [Phone], [Email]
- **Security Officer**: [Name], [Phone], [Email]
- **Management Escalation**: [Name], [Phone], [Email]

### Secondary Contacts
- **Backup Operations Lead**: [Name], [Phone], [Email]
- **On-Call Rotation**: [Current schedule or link to schedule]
- **Vendor Support**:
  - AWS Support: [Phone], [Web Portal Link]
  - Azure Support: [Phone], [Web Portal Link]
  - Database Vendor: [Name], [Phone], [Contract Number]
  - Network Equipment Vendor: [Name], [Phone], [Contract Number]

### Communication Channels
- **Primary**: Slack Channel #dr-operations
- **Backup**: Microsoft Teams Channel DR-Ops
- **Emergency**: Phone Tree (see appendix)
- **Status Page**: https://status.dr-platform.example.com
- **Email Distribution List**: dr-ops@example.com

## Appendix D: Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-15 | Platform Team | Initial release |
| 1.1 | 2026-04-22 | Platform Team | Added validation steps, clarified prerequisites |
| 1.2 | 2026-07-10 | Platform Team | Updated for new monitoring integration, added troubleshooting section |
| 1.3 | 2026-07-20 | Platform Team | Minor corrections and formatting improvements |

---
*This runbook is a living document and should be reviewed and updated quarterly or after any significant failover/failback event.*
*Last Updated: 2026-07-22*
*Version: 1.3*
*Reviewed By: Platform Operations Team*
*Approved By: Director of Platform Operations*