# CloudKart — Scalable Multi-AZ E-Commerce Platform on AWS

**CloudKart** is a containerized, multi-tier e-commerce web application built with **Python Flask**, **MySQL 8.0**, and **Docker**, and provisioned end-to-end on **Amazon Web Services (`ap-south-1`)** using **Terraform** Infrastructure as Code.

The project demonstrates production-grade cloud architecture principles: Multi-Availability Zone high availability, horizontal auto-scaling behind an Application Load Balancer, isolated private network tiers for application compute and relational storage, IAM least-privilege roles without hardcoded credentials, and automated teardown via Terraform.

---

## System Architecture

```text
                        ┌──────────────────────┐
                        │    Internet Users    │
                        └──────────┬───────────┘
                                   │ HTTP :80
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ AWS VPC: cloudkart-vpc (10.0.0.0/16) — Region: ap-south-1 (Mumbai)      │
│                                                                         │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │ Public Subnets (ap-south-1a, ap-south-1b)                         │  │
│  │  • Application Load Balancer (cloudkart-alb) — Port 80            │  │
│  │  • NAT Gateway (cloudkart-nat-gw) + Internet Gateway              │  │
│  └───────────────────────────────┬───────────────────────────────────┘  │
│                                  │ HTTP :5000 (Health check: /health)   │
│                                  ▼                                      │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │ Private App Subnets (ap-south-1a, ap-south-1b)                    │  │
│  │  • Auto Scaling Group (cloudkart-asg: Min 1, Desired 2, Max 4)    │  │
│  │  • EC2 t3.micro instances running Docker (cloudkart-web)          │  │
│  │  • IAM Instance Profile (ECR Pull + S3 Access + SSM Management)   │  │
│  └───────────────┬───────────────────────────────────┬───────────────┘  │
│                  │ MySQL :3306                       │ HTTPS (IAM Role) │
│                  ▼                                   ▼                  │
│  ┌────────────────────────────────────┐   ┌──────────────────────────┐  │
│  │ Private DB Subnets (1a & 1b)       │   │ AWS Managed Services     │  │
│  │  • Amazon RDS MySQL 8.0            │   │  • Amazon ECR (Images)   │  │
│  │  • db.t4g.micro (No Public Access) │   │  • Amazon S3 (Assets)    │  │
│  └────────────────────────────────────┘   │  • CloudWatch & SSM      │  │
│                                           └──────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────┘
```

### Key Architectural & Security Highlights
* **Three-Tier Network Isolation (`Amazon VPC`):** Custom `10.0.0.0/16` VPC partitioned across two Availability Zones (`ap-south-1a` and `ap-south-1b`) into **Public Subnets** (ALB & NAT Gateway), **Private App Subnets** (EC2 Auto Scaling instances), and **Isolated Private DB Subnets** (RDS MySQL with no route to the Internet Gateway).
* **Chained Security Groups (Defense in Depth):**
  * `cloudkart-alb-sg`: Accepts inbound HTTP (`80`) from `0.0.0.0/0`.
  * `cloudkart-app-sg`: Accepts inbound traffic on port `5000` **only** from `cloudkart-alb-sg` (zero direct public access to EC2).
  * `cloudkart-db-sg`: Accepts inbound MySQL traffic on port `3306` **only** from `cloudkart-app-sg`.
* **Zero-Credential EC2 Instances (`IAM` & `SSM`):** EC2 instances authenticate to **Amazon ECR**, **Amazon S3**, and **AWS Systems Manager (SSM)** through an attached IAM Instance Profile rather than stored AWS access keys. Database schema (`schema.sql`) and seed data (`seed.sql`) were executed on private RDS via **SSM Run Command**, eliminating the need for a public bastion host or SSH port `22`.
* **Stateless Container Verification:** Each Flask container surfaces its runtime Docker container ID (`Served by container: <id>`) in the UI banner and `/health` JSON endpoint, allowing live visual verification of round-robin load distribution across Availability Zones.

---

## Technologies & AWS Services Used

### Application, Container & IaC Stack

| Technology | Role in CloudKart | How It Was Implemented |
| :--- | :--- | :--- |
| **HTML5, CSS3, JavaScript** | Frontend UI | Responsive storefront templates (`templates/`), category filters, product search, shopping cart UI, and order history views (`static/`). |
| **Python 3 & Flask** | Backend Web & REST API | Handles user authentication, session state, product catalog queries, cart operations, transactional checkout, and the `/health` check endpoint (`app.py`). |
| **MySQL 8.0** | Relational Database | Stores normalized relational data across `users`, `products`, `cart_items`, `orders`, and `order_items` (`database/schema.sql` & `seed.sql`). |
| **Docker & Docker Compose** | Containerization | `Dockerfile` packages the Flask application into a portable image; `docker-compose.yml` orchestrates local multi-container app + MySQL development. |
| **Terraform (HCL)** | Infrastructure as Code | Modular `.tf` files (`vpc.tf`, `security.tf`, `s3_rds.tf`, `compute_alb.tf`, `variables.tf`, `outputs.tf`) provision and destroy all 34 AWS resources declaratively. |
| **Linux (Amazon Linux 2023)** | Server Administration | EC2 instances bootstrap Docker, authenticate with ECR, and launch containers automatically via bash `user_data` scripts and SSM shell commands. |

### AWS Cloud Services

| AWS Service | Purpose in Architecture |
| :--- | :--- |
| **Amazon VPC** | Provides network isolation across `ap-south-1a` and `ap-south-1b` with 6 subnets, route tables, an Internet Gateway, and a NAT Gateway for private outbound updates/pulls. |
| **Application Load Balancer (ALB)** | Serves as the single public entry point (`port 80`), distributing incoming HTTP requests across healthy EC2 targets on `port 5000` via `/health` probes. |
| **Amazon EC2 & Auto Scaling Group** | Runs containerized Flask instances (`t3.micro`) across multiple AZs (`Min: 1, Desired: 2, Max: 4`) with automated self-healing and capacity adjustments. |
| **Amazon RDS for MySQL** | Managed MySQL 8.0 instance (`db.t4g.micro`) deployed inside private DB subnets with `Publicly accessible: No`. |
| **Amazon ECR** | Private Docker container registry hosting the `cloudkart-web:latest` image pulled by EC2 instances at boot. |
| **Amazon S3** | Private object storage bucket (`cloudkart-assets-<account-id>`) with `Block all public access` enabled for application assets and deployment artifacts. |
| **Amazon CloudWatch** | Collects EC2/ALB metrics and powers target-tracking scaling alarms (`ASGAverageCPUUtilization` at 60%) to scale instances out under load and scale in when idle. |
| **AWS IAM & Systems Manager (SSM)** | Enforces least-privilege service permissions via EC2 instance profiles and enables secure remote database initialization without SSH or bastion hosts. |

---

## Repository Structure

```text
aws-scalable-ecommerce/
├── app.py                        # Flask web application & /health API endpoint
├── requirements.txt              # Python package dependencies
├── Dockerfile                    # Container image build instructions for CloudKart web tier
├── docker-compose.yml            # Local development environment (Flask + MySQL)
├── database/
│   ├── schema.sql                # Relational database schema (users, products, orders, etc.)
│   └── seed.sql                  # Initial product catalog seed records
├── static/                       # Stylesheets and frontend assets
├── templates/                    # Jinja2 HTML templates (storefront, login/register, cart, orders)
├── terraform/
│   ├── providers.tf              # Terraform & AWS provider version constraints
│   ├── variables.tf              # Input variables (region, CIDR blocks, DB credentials, image URI)
│   ├── vpc.tf                    # VPC, 6 Multi-AZ subnets, IGW, NAT Gateway, and route tables
│   ├── security.tf               # Chained Security Groups (ALB -> App -> RDS)
│   ├── s3_rds.tf                 # Private S3 bucket & private RDS MySQL 8.0 instance
│   ├── compute_alb.tf            # IAM roles, Launch Template, ASG, ALB, Target Group, CPU policy
│   ├── outputs.tf                # Outputs for ALB DNS name, RDS endpoint, and S3 bucket name
│   └── terraform.tfvars.example  # Template for environment-specific Terraform variables
└── screenshots/                  # End-to-end application & AWS infrastructure verification
```

---

## How to Run & Deploy

### 1. Local Testing with Docker Compose
```bash
docker compose up --build -d
# Access the local storefront at http://localhost:5000
```

### 2. Build & Push Docker Image to Amazon ECR
```bash
aws ecr get-login-password --region ap-south-1 | docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.ap-south-1.amazonaws.com
docker build -t cloudkart-web .
docker tag cloudkart-web:latest <ACCOUNT_ID>[.dkr.ecr.ap-south-1.amazonaws.com/cloudkart-web:latest](https://.dkr.ecr.ap-south-1.amazonaws.com/cloudkart-web:latest)
docker push <ACCOUNT_ID>[.dkr.ecr.ap-south-1.amazonaws.com/cloudkart-web:latest](https://.dkr.ecr.ap-south-1.amazonaws.com/cloudkart-web:latest)
```

### 3. Provision AWS Infrastructure with Terraform
```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
# Populate ecr_image_uri, db_password, flask_secret_key, and s3_bucket_name in terraform.tfvars

terraform init
terraform plan
terraform apply -auto-approve
```

### 4. Clean Up Resources
```bash
terraform destroy -auto-approve
```

---

## Deployment Verification & Screenshots

### 1. Live Load-Balanced Storefront (`01-live-storefront.png`)
![Live Storefront](screenshots/01-live-storefront.png)
* **What this proves:** The public Application Load Balancer routes traffic to containerized Flask instances pulling seeded product records from private RDS MySQL. The top-left sub-header (`Served by container: 422a7bcdd893`) confirms container-level request routing, while updated stock counts (`19` and `59` remaining) and the active logged-in session (`Gowrish Shenoy (customer)`) verify live database reads and inventory updates.

---

### 2. Multi-AZ VPC Resource Map (`02-vpc-resource-map.png`)
![VPC Resource Map](screenshots/02-vpc-resource-map.png)
* **What this proves:** `cloudkart-vpc` (`10.0.0.0/16`) spans two Availability Zones (`ap-south-1a` and `ap-south-1b`) with 6 isolated subnets—2 public subnets routed via `cloudkart-public-rt` to the Internet Gateway, 2 private application subnets routed via `cloudkart-private-rt` to the NAT Gateway, and 2 isolated private database subnets with no internet route.

---

### 3. Application Load Balancer Target Group (`03-alb-target-group.png`)
![ALB Target Group](screenshots/03-alb-target-group.png)
* **What this proves:** Target group `cloudkart-tg` forwards HTTP traffic from `cloudkart-alb` to private EC2 instances on container port `5000`, passing `/health` checks with green `Healthy` status.

---

### 4. EC2 Auto Scaling Group & CloudWatch Scaling Activity (`04-auto-scaling-activity.png`)
![Auto Scaling Activity](screenshots/04-auto-scaling-activity.png)
* **What this proves:** `cloudkart-asg` (`Min: 1, Max: 4`) dynamically manages compute capacity across Availability Zones. When average CPU stayed below the 60% target threshold, the CloudWatch target-tracking policy (`cloudkart-cpu-scaling`) automatically triggered a scale-in event to terminate idle capacity and optimize cost.

---

### 5. Private Amazon RDS MySQL 8.0 Instance (`05-rds-private-db.png`)
![RDS Private DB](screenshots/05-rds-private-db.png)
* **What this proves:** The managed MySQL 8.0 database (`cloudkart-db`, `db.t4g.micro`) runs in an `Available` state inside private DB subnets with `Publicly accessible: No`, reachable only from the application tier security group on port `3306`.

---

### 6. Amazon ECR Container Repository (`06-ecr-image.png`)
![ECR Repository](screenshots/06-ecr-image.png)
* **What this proves:** The production Flask Docker image (`cloudkart-web:latest`) is stored securely in a private Amazon ECR repository in `ap-south-1` and pulled automatically by EC2 instances during launch.

---

### 7. Private Amazon S3 Assets Bucket (`07-s3-private-bucket.png`)
![S3 Private Bucket](screenshots/07-s3-private-bucket.png)
* **What this proves:** The `cloudkart-assets` S3 bucket enforces **Block all public access: On**, restricting object reads/writes strictly to authorized IAM roles.

---

### 8. Transactional Order Persistence (`08-orders-history.png`)
![Order History](screenshots/08-orders-history.png)
* **What this proves:** End-to-end ACID database persistence across stateless container requests—orders placed through the storefront are committed to `orders` and `order_items` tables in RDS MySQL and retrieved reliably in the customer's **My Orders** view.