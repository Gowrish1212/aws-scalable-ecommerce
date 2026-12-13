output "alb_dns_name" {
  description = "Public URL of the CloudKart Application Load Balancer"
  value       = "http://${aws_lb.alb.dns_name}"
}

output "rds_endpoint" {
  description = "Private RDS MySQL endpoint"
  value       = aws_db_instance.mysql.address
}

output "s3_bucket_name" {
  description = "Private S3 bucket for product assets"
  value       = aws_s3_bucket.assets.bucket
}
