# Deployment Guide

This guide provides detailed instructions for deploying the Book Management System to AWS.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [AWS Infrastructure Setup](#aws-infrastructure-setup)
3. [Database Setup](#database-setup)
4. [Application Deployment](#application-deployment)
5. [Post-Deployment](#post-deployment)
6. [Monitoring and Maintenance](#monitoring-and-maintenance)

## Prerequisites

### Required Tools

- AWS CLI (v2.x)
- Docker (v20.x+)
- Python 3.11+
- PostgreSQL client

### AWS Account Requirements

- IAM user with appropriate permissions
- Access to the following services:
  - ECS (Elastic Container Service)
  - ECR (Elastic Container Registry)
  - RDS (Relational Database Service)
  - ElastiCache (optional)
  - S3
  - CloudWatch
  - Secrets Manager
  - VPC

## AWS Infrastructure Setup

### 1. Create VPC and Networking

```bash
# Create VPC
aws ec2 create-vpc --cidr-block 10.0.0.0/16 --tag-specifications 'ResourceType=vpc,Tags=[{Key=Name,Value=book-management-vpc}]'

# Create subnets (at least 2 for high availability)
aws ec2 create-subnet --vpc-id vpc-xxxxx --cidr-block 10.0.1.0/24 --availability-zone us-east-1a
aws ec2 create-subnet --vpc-id vpc-xxxxx --cidr-block 10.0.2.0/24 --availability-zone us-east-1b

# Create Internet Gateway
aws ec2 create-internet-gateway --tag-specifications 'ResourceType=internet-gateway,Tags=[{Key=Name,Value=book-management-igw}]'
aws ec2 attach-internet-gateway --vpc-id vpc-xxxxx --internet-gateway-id igw-xxxxx

# Create security groups
aws ec2 create-security-group --group-name book-api-sg --description "Security group for Book API" --vpc-id vpc-xxxxx
aws ec2 create-security-group --group-name book-db-sg --description "Security group for Book DB" --vpc-id vpc-xxxxx
```

### 2. Create ECR Repository

```bash
# Create repository
aws ecr create-repository --repository-name book-management --region us-east-1

# Get login credentials
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com
```

### 3. Set Up RDS PostgreSQL

```bash
# Create DB subnet group
aws rds create-db-subnet-group \
  --db-subnet-group-name book-db-subnet-group \
  --db-subnet-group-description "Subnet group for Book DB" \
  --subnet-ids subnet-xxxxx subnet-yyyyy

# Create RDS instance
aws rds create-db-instance \
  --db-instance-identifier book-management-db \
  --db-instance-class db.t3.micro \
  --engine postgres \
  --engine-version 15.3 \
  --master-username postgres \
  --master-user-password YOUR_PASSWORD \
  --allocated-storage 20 \
  --vpc-security-group-ids sg-xxxxx \
  --db-subnet-group-name book-db-subnet-group \
  --backup-retention-period 7 \
  --preferred-backup-window "03:00-04:00" \
  --preferred-maintenance-window "mon:04:00-mon:05:00"
```

### 4. Set Up ElastiCache (Optional)

```bash
# Create cache subnet group
aws elasticache create-cache-subnet-group \
  --cache-subnet-group-name book-cache-subnet-group \
  --cache-subnet-group-description "Subnet group for Book Cache" \
  --subnet-ids subnet-xxxxx subnet-yyyyy

# Create Redis cluster
aws elasticache create-cache-cluster \
  --cache-cluster-id book-management-cache \
  --cache-node-type cache.t3.micro \
  --engine redis \
  --num-cache-nodes 1 \
  --cache-subnet-group-name book-cache-subnet-group \
  --security-group-ids sg-xxxxx
```

### 5. Create S3 Bucket for ML Models

```bash
aws s3 mb s3://book-management-models --region us-east-1

# Upload ML models
aws s3 cp ml_models/ s3://book-management-models/ml_models/ --recursive
```

## Database Setup

### 1. Initialize Database

```bash
# Connect to RDS instance
psql -h your-rds-endpoint.rds.amazonaws.com -U postgres -d postgres

# Create database
CREATE DATABASE bookdb;

# Exit and reconnect to new database
\c bookdb

# Run initialization script (from local machine)
DATABASE_URL=postgresql+asyncpg://postgres:password@your-rds-endpoint.rds.amazonaws.com:5432/bookdb python scripts/init_db.py
```

### 2. Store Secrets in AWS Secrets Manager

```bash
# Database URL
aws secretsmanager create-secret \
  --name book-db-url \
  --secret-string "postgresql+asyncpg://postgres:password@your-rds-endpoint.rds.amazonaws.com:5432/bookdb"

# Secret Key
aws secretsmanager create-secret \
  --name book-secret-key \
  --secret-string "your-production-secret-key-here"

# Redis Host (if using ElastiCache)
aws secretsmanager create-secret \
  --name redis-host \
  --secret-string "your-redis-endpoint.cache.amazonaws.com"
```

## Application Deployment

### 1. Build and Push Docker Image

```bash
# Build image
docker build -t book-management:latest -f aws_config/Dockerfile .

# Tag image
docker tag book-management:latest YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/book-management:latest

# Push to ECR
docker push YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/book-management:latest
```

### 2. Create ECS Cluster

```bash
aws ecs create-cluster --cluster-name book-management-cluster
```

### 3. Register Task Definition

Update `aws_config/ecs-task-definition.json` with your values:
- Replace `YOUR_ACCOUNT_ID` with your AWS account ID
- Replace `YOUR_REGION` with your AWS region
- Update secret ARNs

```bash
aws ecs register-task-definition --cli-input-json file://aws_config/ecs-task-definition.json
```

### 4. Create Application Load Balancer

```bash
# Create ALB
aws elbv2 create-load-balancer \
  --name book-management-alb \
  --subnets subnet-xxxxx subnet-yyyyy \
  --security-groups sg-xxxxx

# Create target group
aws elbv2 create-target-group \
  --name book-api-targets \
  --protocol HTTP \
  --port 8000 \
  --vpc-id vpc-xxxxx \
  --target-type ip \
  --health-check-path /health

# Create listener
aws elbv2 create-listener \
  --load-balancer-arn arn:aws:elasticloadbalancing:... \
  --protocol HTTP \
  --port 80 \
  --default-actions Type=forward,TargetGroupArn=arn:aws:elasticloadbalancing:...
```

### 5. Create ECS Service

```bash
aws ecs create-service \
  --cluster book-management-cluster \
  --service-name book-management-service \
  --task-definition book-management-system \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-xxxxx,subnet-yyyyy],securityGroups=[sg-xxxxx],assignPublicIp=ENABLED}" \
  --load-balancers "targetGroupArn=arn:aws:elasticloadbalancing:...,containerName=book-api,containerPort=8000"
```

## Post-Deployment

### 1. Verify Deployment

```bash
# Check service status
aws ecs describe-services --cluster book-management-cluster --services book-management-service

# Check task status
aws ecs list-tasks --cluster book-management-cluster --service-name book-management-service

# Get ALB DNS name
aws elbv2 describe-load-balancers --names book-management-alb --query 'LoadBalancers[0].DNSName'
```

### 2. Test API

```bash
# Health check
curl http://your-alb-dns-name/health

# Get token
curl -X POST "http://your-alb-dns-name/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=secret"

# Test API
curl -X GET "http://your-alb-dns-name/books" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 3. Set Up Custom Domain (Optional)

```bash
# Create Route 53 hosted zone
aws route53 create-hosted-zone --name yourdomain.com --caller-reference $(date +%s)

# Create A record pointing to ALB
aws route53 change-resource-record-sets --hosted-zone-id Z1234567890ABC --change-batch file://route53-change.json
```

### 4. Enable HTTPS (Optional)

```bash
# Request certificate from ACM
aws acm request-certificate \
  --domain-name api.yourdomain.com \
  --validation-method DNS

# Add HTTPS listener to ALB
aws elbv2 create-listener \
  --load-balancer-arn arn:aws:elasticloadbalancing:... \
  --protocol HTTPS \
  --port 443 \
  --certificates CertificateArn=arn:aws:acm:... \
  --default-actions Type=forward,TargetGroupArn=arn:aws:elasticloadbalancing:...
```

## Monitoring and Maintenance

### 1. CloudWatch Logs

```bash
# View logs
aws logs tail /ecs/book-management-system --follow

# Create log insights query
aws logs start-query \
  --log-group-name /ecs/book-management-system \
  --start-time $(date -d '1 hour ago' +%s) \
  --end-time $(date +%s) \
  --query-string 'fields @timestamp, @message | filter @message like /ERROR/ | sort @timestamp desc'
```

### 2. Set Up Alarms

```bash
# CPU utilization alarm
aws cloudwatch put-metric-alarm \
  --alarm-name book-api-high-cpu \
  --alarm-description "Alert when CPU exceeds 80%" \
  --metric-name CPUUtilization \
  --namespace AWS/ECS \
  --statistic Average \
  --period 300 \
  --threshold 80 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2

# Memory utilization alarm
aws cloudwatch put-metric-alarm \
  --alarm-name book-api-high-memory \
  --alarm-description "Alert when memory exceeds 80%" \
  --metric-name MemoryUtilization \
  --namespace AWS/ECS \
  --statistic Average \
  --period 300 \
  --threshold 80 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2
```

### 3. Auto Scaling

```bash
# Register scalable target
aws application-autoscaling register-scalable-target \
  --service-namespace ecs \
  --resource-id service/book-management-cluster/book-management-service \
  --scalable-dimension ecs:service:DesiredCount \
  --min-capacity 2 \
  --max-capacity 10

# Create scaling policy
aws application-autoscaling put-scaling-policy \
  --service-namespace ecs \
  --resource-id service/book-management-cluster/book-management-service \
  --scalable-dimension ecs:service:DesiredCount \
  --policy-name book-api-cpu-scaling \
  --policy-type TargetTrackingScaling \
  --target-tracking-scaling-policy-configuration file://scaling-policy.json
```

### 4. Backup Strategy

- RDS automated backups (configured during creation)
- Manual snapshots before major updates
- S3 versioning for ML models

### 5. Update Deployment

```bash
# Build and push new image
docker build -t book-management:v2 -f aws_config/Dockerfile .
docker tag book-management:v2 YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/book-management:v2
docker push YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/book-management:v2

# Update task definition
# (Edit ecs-task-definition.json with new image tag)
aws ecs register-task-definition --cli-input-json file://aws_config/ecs-task-definition.json

# Update service
aws ecs update-service \
  --cluster book-management-cluster \
  --service book-management-service \
  --task-definition book-management-system:2
```

## Troubleshooting

### Common Issues

1. **Task fails to start**
   - Check CloudWatch logs
   - Verify security group rules
   - Ensure secrets are accessible

2. **Database connection issues**
   - Verify RDS security group allows ECS tasks
   - Check database credentials in Secrets Manager
   - Ensure RDS is in same VPC

3. **High latency**
   - Check CloudWatch metrics
   - Consider increasing task count
   - Enable ElastiCache

## Cost Optimization

- Use Fargate Spot for non-production environments
- Right-size RDS instance based on usage
- Enable S3 lifecycle policies
- Use Reserved Instances for predictable workloads

## Security Best Practices

- Rotate secrets regularly
- Enable VPC Flow Logs
- Use IAM roles with least privilege
- Enable AWS WAF on ALB
- Regular security audits

## Support

For deployment issues:
- Check CloudWatch logs
- Review AWS service health dashboard
- Consult AWS documentation