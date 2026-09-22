# Production Environment
# Full HA with Multi-AZ, auto-scaling, deletion protection

terraform {
  required_version = ">= 1.5"

  backend "s3" {
    bucket         = "competitor-intel-terraform-state"
    key            = "prod/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    dynamodb_table = "terraform-state-lock"
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Environment = "prod"
      ManagedBy   = "terraform"
      Project     = "competitor-intel"
    }
  }
}

# ── VPC ───────────────────────────────────────────────────────────
module "vpc" {
  source = "../../modules/vpc"

  name       = "ci-prod"
  cidr_block = "10.2.0.0/16"
  az_count   = 2
}

# ── ECR ───────────────────────────────────────────────────────────
module "ecr" {
  source = "../../modules/ecr"

  name = "ci-prod"
}

# ── ALB ───────────────────────────────────────────────────────────
module "alb" {
  source = "../../modules/alb"

  name               = "ci-prod"
  vpc_id             = module.vpc.vpc_id
  public_subnet_ids  = module.vpc.public_subnet_ids
  certificate_arn    = var.certificate_arn
}

# ── ECS ───────────────────────────────────────────────────────────
module "ecs" {
  source = "../../modules/ecs"

  name                   = "ci-prod"
  vpc_id                 = module.vpc.vpc_id
  private_subnet_ids     = module.vpc.private_subnet_ids
  alb_security_group_id  = module.alb.security_group_id
  alb_target_group_arns  = module.alb.target_group_arns
  ecr_repository_url     = module.ecr.api_repository_url
  cpu                    = 512
  memory                 = 1024
  desired_count          = 2

  environment = {
    DATABASE_URL     = "postgresql+asyncpg://${module.rds.master_username}:${module.rds.password}@${module.rds.endpoint}:5432/${module.rds.database_name}"
    REDIS_URL        = "rediss://${module.redis.endpoint}:6379/0"
    CELERY_BROKER_URL = "rediss://${module.redis.endpoint}:6379/0"
    ENVIRONMENT      = "prod"
  }
}

# ── RDS ───────────────────────────────────────────────────────────
module "rds" {
  source = "../../modules/rds"

  name                   = "ci-prod"
  vpc_id                 = module.vpc.vpc_id
  subnet_ids             = module.vpc.private_subnet_ids
  ecs_security_group_id  = module.ecs.security_group_id
  instance_class         = "db.r6g.large"
  allocated_storage      = 50
  multi_az               = true
  environment            = "prod"
}

# ── Redis ─────────────────────────────────────────────────────────
module "redis" {
  source = "../../modules/redis"

  name                   = "ci-prod"
  vpc_id                 = module.vpc.vpc_id
  subnet_ids             = module.vpc.private_subnet_ids
  ecs_security_group_id  = module.ecs.security_group_id
  node_type              = "cache.r6g.large"
  num_cache_nodes        = 2
}

# ── S3 ────────────────────────────────────────────────────────────
module "s3" {
  source = "../../modules/s3"

  name        = "ci"
  environment = "prod"
}

# ── IAM ───────────────────────────────────────────────────────────
module "iam" {
  source = "../../modules/iam"

  name = "ci-prod"
}

# ── CloudWatch Alarms ────────────────────────────────────────────
resource "aws_cloudwatch_metric_alarm" "api_cpu_high" {
  alarm_name          = "ci-prod-api-cpu-high"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 3
  metric_name         = "CPUUtilization"
  namespace           = "AWS/ECS"
  period              = 60
  statistic           = "Average"
  threshold           = 80
  alarm_description   = "API CPU > 80% for 3 minutes"
  alarm_actions       = [var.sns_topic_arn]

  dimensions = {
    ClusterName = module.ecs.cluster_name
    ServiceName = module.ecs.api_service_name
  }
}

resource "aws_cloudwatch_metric_alarm" "api_error_rate" {
  alarm_name          = "ci-prod-api-error-rate"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 3
  metric_name         = "5XXError"
  namespace           = "AWS/ApplicationELB"
  period              = 60
  statistic           = "Sum"
  threshold           = 10
  alarm_description   = "API 5xx error rate > 1%"
  alarm_actions       = [var.sns_topic_arn]
}
