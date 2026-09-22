variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "certificate_arn" {
  type        = string
  description = "ACM certificate ARN for HTTPS"
}

variable "sns_topic_arn" {
  type        = string
  description = "SNS topic ARN for alerts"
}
