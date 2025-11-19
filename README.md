# AI-Powered Remote Plant Watering System

## Project Overview

Developed as my IoT TFC graduation capstone project, this system solves the common problem of plant care during travel. When faced with a month-long trip and no plant caretaker, I created an autonomous watering solution powered by AWS cloud services and conversational AI. The system enables natural language interactions through Amazon Nova, allowing users to query soil conditions, system status, and device history while providing intelligent watering control and plant care recommendations.

## System Architecture

![AI-Powered Plant Watering System Architecture](Capstone.png)
*AWS System Architecture*

### AWS Cloud Infrastructure
The backbone of this project leverages several AWS services deployed using Infrastructure as Code (IaC) principles:

**Deployment Strategy:**
- **AWS CDK (Python)**: Defines and deploys all cloud resources as code
- **Single Stack Deployment**: All components deployed together with `cdk deploy`

**Core Services:**
- **AWS IoT Core**: Manages secure communication between the Raspberry Pi and cloud services through MQTT topics
- **IoT Rules**: Automatically route sensor data to DynamoDB and trigger Lambda functions based on conditions
- **Amazon DynamoDB**: Stores historical sensor readings and device state with automatic scaling
- **AWS Lambda**: Processes AI requests, manages pump control, and handles device status monitoring
- **Amazon Bedrock (Nova)**: Provides natural language AI capabilities for conversational plant care assistance

### Edge Hardware (Raspberry Pi)
The physical plant monitoring system consists of:

- **Raspberry Pi 4**: Acts as the IoT gateway and local controller
- **Soil Moisture Sensor**: Continuously monitors plant hydration levels
- **Water Pump**: 12V DC Motor 
- **Relay Module**: Switches the DC motor on/off based on commands
- **AWS IoT Device SDK**: Enables secure, bidirectional communication with AWS IoT Core

### Key Features
- **Natural Language Interface**: Ask questions like "How's my plant?", "Water my plant" or "Is the system active?"
- **Real-time Monitoring**: Continuous soil moisture tracking with historical data
- **Automatic Watering**: AI-assisted pump activation with user confirmation
- **Remote Access**: Monitor and control from anywhere with internet connection
- **Activity Tracking**: Detailed timestamps of device activity and sensor readings
- **Conversation Memory**: Maintains context across multiple interactions

## Data Flow

1. **Sensor Reading**: Raspberry Pi reads soil moisture every 10 seconds (simulated reading for now)
2. **Data Transmission**: Sensor data published to `capstone/sensor` IoT topic
3. **Storage**: IoT Rule automatically stores data in DynamoDB
4. **User Interaction**: User sends natural language query to `capstone/bedrock/input`
5. **AI Processing**: Lambda function processes request using Amazon Nova
6. **Response**: AI response sent back via `capstone/bedrock/output`
7. **Pump Control**: If watering requested, command sent to `capstone/pump/control`
8. **Device Action**: Raspberry Pi activates pump relay for 10 seconds

## CDK Python Project

This is a CDK development project with Python for deploying the cloud infrastructure.

The `cdk.json` file tells the CDK Toolkit how to execute your app.

This project is set up like a standard Python project. The initialization
process also creates a virtualenv within this project, stored under the `.venv`
directory.

To manually create a virtualenv on MacOS and Linux:

```
$ python3 -m venv .venv
```

After the init process completes and the virtualenv is created, you can use the following
step to activate your virtualenv.

```
$ source .venv/bin/activate
```

If you are a Windows platform, you would activate the virtualenv like this:

```
% .venv\Scripts\activate.bat
```

Once the virtualenv is activated, you can install the required dependencies.

```
$ pip install -r requirements.txt
```

At this point you can now synthesize the CloudFormation template for this code.

```
$ cdk synth
```

## Project Structure

```
Remote_Water_Plant/
├── source/
│   ├── lambda_bedrock.py          # AI conversation handler
│   ├── raspberry_pi_controller.py  # Pi sensor & pump controller
│   ├── sensor_simulator.py         # Development testing script
│   └── bedrock_v2.py              # Desktop chat client
├── remote_water_plant/
│   └── remote_water_plant_stack.py # CDK infrastructure definition
├── certs/                          # IoT device certificates
└── README.md
```

## Setup Instructions

### Prerequisites
- AWS Account with appropriate permissions
- AWS CLI configured
- Node.js (for CDK)
- Python 3.9+
- Raspberry Pi 4 with Raspberry Pi OS

### Cloud Infrastructure Deployment

1. **Clone and Setup**
```bash
git clone <repository-url>
cd Remote_Water_Plant
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate.bat
pip install -r requirements.txt
```

2. **Bootstrap CDK (first time only)**
```bash
cdk bootstrap
```

3. **Deploy Infrastructure**
```bash
cdk deploy
```

### Raspberry Pi Setup

1. **Install Dependencies**
```bash
sudo apt update
sudo apt install python3-pip
pip3 install boto3 awsiotsdk RPi.GPIO
```

2. **Configure AWS Credentials**
```bash
aws configure
```

3. **Setup IoT Certificates**
- Create IoT Thing in AWS Console
- Download certificates to `certs/` directory
- Update certificate paths in `raspberry_pi_controller.py`

4. **Run Controller**
```bash
python3 raspberry_pi_controller.py
```

## Usage Examples

**Natural Language Queries:**
- "How's my plant doing?"
- "What's the soil moisture?"
- "Is the system online?"
- "When was the device last active?"
- "Water my plant"
- "Should I water the plant?"

**System Responses:**
- "Your plant looks good! Moisture is at 65% and the system is currently active."
- "Your system is offline - it was last active on 12/15/2024 at 14:30:15."
- "Your plant's moisture is 25%. Want me to activate the pump? Just say 'yes' to confirm."

## Technical Highlights

- **Serverless Architecture**: No servers to manage, automatic scaling
- **Real-time Communication**: MQTT for low-latency device communication
- **AI-Powered Interface**: Natural language processing with Amazon Nova
- **Fault Tolerance**: Device Shadow for offline resilience
- **Security**: Certificate-based device authentication
- **Cost Effective**: Pay-per-use pricing model

## Future Enhancements

- Multiple plant support
- Mobile app interface
- Weather API integration
- Automated watering schedules
- Plant health analytics
- Camera integration for visual monitoring

## CDK Commands

 * `cdk ls`          list all stacks in the app
 * `cdk synth`       emits the synthesized CloudFormation template
 * `cdk deploy`      deploy this stack to your default AWS account/region
 * `cdk diff`        compare deployed stack with current state
 * `cdk docs`        open CDK documentation

---

*This project demonstrates practical IoT implementation, cloud architecture design, and AI integration - showcasing skills in AWS services, Python development, hardware integration, and system design.*
# AI-Powered-Remote-Plant-Watering-System-V2
