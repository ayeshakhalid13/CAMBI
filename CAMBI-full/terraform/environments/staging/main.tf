# Staging Environment
# Pre-production validation

terraform {
  required_version = ">= 1.5"

  backend "s3" {
    bucket         = "competitor-intel-terraform-state"
    key            = "staging/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    dynamodb_table = "terraform-state-lock"
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Environment = "staging"
      ManagedBy   = "terraform"
      Project     = "competitor-intel"
    }
  }
}

# ── VPC ───────────────────────────────────────────────────────────
module "vpc" {
  source = "../../modules/vpc"

  name       = "ci-staging"
  cidr_block = "10.1.0.0/16"
  az_count   = 2
}

# ── ECR ───────────────────────────────────────────────────────────
module "ecr" {
  source = "../../modules/ecr"

  name = "ci-staging"
}

# ── ALB ───────────────────────────────────────────────────────────
module "alb" {
  source = "../../modules/alb"

  name               = "ci-staging"
  vpc_id             = module.vpc.vpc_id
  public_subnet_ids  = module.vpc.public_subnet_ids
  certificate_arn    = var.certificate_arn
}

# ── ECS ───────────────────────────────────────────────────────────
module "ecs" {
  source = "../../modules/ecs"

  name                   = "ci-staging"
  vpc_id                 = module.vpc.vpc_id
  private_subnet_ids     = module.vpc.private_subnet_ids
  alb_security_group_id  = module.alb.security_group_id
  alb_target_group_arns  = module.alb.target_group_arns
  ecr_repository_url     = module.ecr.api_repository_url
  cpu                    = 512
  memory                 = 1024
  desired_count          = 1

  environment = {
    DATABASE_URL     = "postgresql+asyncpg://${module.rds.master_username}:${module.rds.password}@${module.rds.endpoint}:5432/${module.rds.database_name}"
    REDIS_URL        = "rediss://${module.redis.endpoint}:6379/0"
    CELERY_BROKER_URL = "rediss://${module.redis.endpoint}:6379/0"
    ENVIRONMENT      = "staging"
  }
}

# ── RDS ───────────────────────────────────────────────────────────
module "rds" {
  source = "../../modules/rds"

  name                   = "ci-staging"
  vpc_id                 = module.vpc.vpc_id
  subnet_ids             = module.vpc.private_subnet_ids
  ecs_security_group_id  = module.ecs.security_group_id
  instance_class         = "db.t3.small"
  allocated_storage      = 20
  multi_az               = false
  environment            = "staging"
}

# ── Redis ─────────────────────────────────────────────────────────
module "redis" {
  source = "../../modules/redis"

  name                   = "ci-staging"
  vpc_id                 = module.vpc.vpc_id
  subnet_ids             = module.vpc.private_subnet_ids
  ecs_security_group_id  = module.ecs.security_group_id
  node_type              = "cache.t3.small"
  num_cache_nodes        = 1
}

# ── S3 ────────────────────────────────────────────────────────────
module "s3" {
  source = "../../modules/s3"

  name        = "ci"
  environment = "staging"
}

# ── IAM ───────────────────────────────────────────────────────────
module "iam" {
  source = "../../modules/iam"

  name = "ci-staging"
}
