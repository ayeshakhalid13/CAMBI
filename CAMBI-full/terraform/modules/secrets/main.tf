# Secrets Module
# Centralized secrets management via AWS Secrets Manager

variable "name" {
  type = string
}

variable "environment" {
  type = string
}

variable "secrets" {
  type = map(string)
  description = "Map of secret_name -> secret_value"
  default     = {}
  sensitive   = true
}

variable "tags" {
  type    = map(string)
  default = {}
}

# ── Secrets ───────────────────────────────────────────────────────
resource "aws_secretsmanager_secret" "app" {
  for_each = var.secrets

  name        = "${var.name}/${var.environment}/${each.key}"
  description = "Application secret: ${each.key} for ${var.environment}"
  tags        = merge(var.tags, { Name = "${var.name}-${each.key}" })
}

resource "aws_secretsmanager_secret_version" "app" {
  for_each = var.secrets

  secret_id = aws_secretsmanager_secret.app[each.key].id
  secret_string = each.value
}

# ── Outputs ───────────────────────────────────────────────────────
output "secret_arns" {
  value = { for k, v in aws_secretsmanager_secret.app : k => v.arn }
}
