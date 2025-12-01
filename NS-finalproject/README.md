## 1. Project Overview

This project builds a supply chain logistics API using Cassandra and Flask.  
The dataset contains shipment orders, freight rates, warehouse costs, plant capacities, and customer information.  
After cleaning and merging all sheets into a single unified table, the dataset is stored in Cassandra and queried through REST endpoints tested in Postman.

### Project Features
- Cassandra NoSQL backend storing the cleaned shipments dataset  
- Flask REST API providing multiple analytical endpoints  
- Queries tested through Postman  
- Metrics include total cost, utilization, efficiency score, delay flags, and VMI comparisons  

## 2. Data Source and Cleaning Process

### 2.1 Raw Dataset

The dataset contains seven sheets:

- OrderList  
- FreightRates  
- WhCosts  
- WhCapacities  
- ProductsPerPlant  
- VmiCustomers  
- PlantPorts  

![Raw Dataset Screenshot](images/raw_dataset.png)


### 2.2 Cleaning Steps

The following transformations were applied:

1. Load all sheets using pandas.  
2. Standardize column names and remove unused fields.  
3. Merge OrderList with FreightRates using carrier, origin port, and weight range.  
4. Add plant port data using PlantPorts.  
5. Add warehouse cost and plant daily capacity.  
6. Compute new fields:
   - ship_cost  
   - total_cost = ship_cost + warehouse_cost × quantity  
   - utilization = quantity / plant_capacity  
   - delay_flag from ahead/late day count  
   - is_vmi from VmiCustomers  
   - efficiency_score combining delivery time and utilization  
7. Produce a final cleaned CSV file imported into Cassandra.

**Please use dataclean.ipynb to have the final dataset.**

### 2.3 Final Cleaned Dataset

![Final DataFrame](images/cleaned_dataframe.png)

Final columns include:
- order_id  
- plant_code  
- carrier  
- origin_port  
- product_id  
- customer  
- mode_dsc  
- tpt_day_cnt  
- ship_cost  
- cost_per_unit  
- total_cost  
- utilization  
- efficiency_score  
- is_vmi  
- delay_flag  

This cleaned dataset is used by the Flask API for all analytical queries.

## 3. Cassandra Setup

### 3.1 Running Cassandra with Docker

Cassandra is launched using Docker.  
Install Docker Desktop, then start Cassandra with:

    docker compose up -d


![Cassandra Container](images/cassandra_container.png)


### 3.2 Creating the Keyspace

Start an interactive Cassandra shell:

    docker exec -it cassandra-db cqlsh



Create the keyspace:

    CREATE KEYSPACE supply_chain
    WITH REPLICATION = { 'class': 'SimpleStrategy', 'replication_factor': 1 };



### 3.3 Table Schema

The cleaned dataset is stored in one main table named shipments:

    CREATE TABLE supply_chain.shipments (
    order_id double PRIMARY KEY,
    carrier text,
    customer text,
    plant_code text,
    origin_port text,
    product_id text,
    mode_dsc text,
    tpt_day_cnt double,
    tpt double,
    ship_cost double,
    cost_per_unit double,
    total_cost double,
    utilization double,
    efficiency_score double,
    is_vmi boolean, 
    delay_flag boolean
    );

![Cassandra Schema](images/schema.png)


### 3.4 Importing the Cleaned CSV

Place cleaned_shipments.csv inside the project directory, then run:

    docker cp /Users/maykevin/Desktop/NS-finalproject/data/cassandra_ready_shipments.csv cassandra-db:/cassandra_ready_shipments.csv


Load it into the table:

    COPY supply_chain.shipments (
        order_id,
        carrier,
        cost_per_unit,
        customer,
        delay_flag,
        efficiency_score,
        is_vmi,
        mode_dsc,
        order_date,
        origin_port,
        plant_code,
        product_id,
        ship_cost,
        total_cost,
        tpt,
        tpt_day_cnt,
        utilization
    )
    FROM '/cassandra_ready_shipments.csv'
    WITH HEADER = TRUE
    AND DELIMITER = ','
    AND NULL = 'NULL';

OR:

    COPY supply_chain.shipments FROM '/cassandra_ready_shipments.csv'
    WITH HEADER = TRUE
    AND DELIMITER = ',';


### 3.5 Verifying the Data

Run a basic check:

    SELECT * FROM supply_chain.shipments LIMIT 5;


Or verify total rows:

    SELECT COUNT(*) FROM shipments ALLOW FILTERING;

## 4. Flask API Setup

### 4.1 Project Structure

The project follows a simple and clean directory layout:

    NS-finalproject/
    │
    ├── app/
    │ ├── init.py
    │ ├── shipments.py # All API routes
    │
    ├── data/
    │ └── cleaned_shipments.csv
    │
    ├── dataclean.ipynb #run it for final dataset
    ├── run-app.py # Starts Flask locally
    ├── docker-compose.yml # Starts Cassandra container
    ├── requirements.txt
    └── README.md


### 4.2 Flask App Initialization

`app/__init__.py` creates the Flask application:

    from flask import Flask

    app = Flask(name)

    from app import shipments



### 4.3 API Routes File

All query logic is inside `app/shipments.py`.

It imports:
- Flask request and response tools  
- Cassandra Python driver (cassandra-driver)  
- Pandas (for simple aggregations on returned rows)

Example header:

    from flask import request, jsonify
    from app import app
    from cassandra.cluster import Cluster
    import pandas as pd

    cluster = Cluster(['127.0.0.1'])
    session = cluster.connect('supply_chain')



### 4.4 Installing Dependencies

Install all required packages with:

    pip install -r requirements.txt



### 4.5 Running the Flask App

From the project root:

    python run-app.py


The API will run on:

    http://127.0.0.1:5001/



### 4.6 Verifying the Home Endpoint

Open Postman:

    GET http://127.0.0.1:5001/


Expected JSON:

    {
    "apiVersion": "v1.0",
    "status": 200,
    "message": "Welcome to Supply Chain Logistics API"
    }



## 5. API Usage Examples

This project exposes several REST endpoints to query shipments stored in Cassandra.  
Below are representative examples of how to use the API through Postman.

### 5.1 Get Shipments by Plant

Example:
GET http://127.0.0.1:5001/api/v1/shipments/plant/PLANT12

Purpose:
Show shipments originating from a selected plant.

![Plant Example Placeholder](images/postman_plant.png)



### 5.2 Get Delayed Shipments

Example:
GET http://127.0.0.1:5001/api/v1/shipments/delayed

Purpose:
Return all shipments where delay_flag = true.

![Delayed Example Placeholder](images/postman_delayed.png)



### 5.3 VMI vs Non-VMI Cost Comparison

Example:
GET http://127.0.0.1:5001/api/v1/shipments/vmi-comparison

Purpose:
Compare the average total cost of VMI and non-VMI customers.

![VMI Example Placeholder](images/postman_vmi.png)


## 6. How to Run the Project

Follow the steps below to start Cassandra, load the dataset, run the Flask API, and test the routes in Postman.


### Step 1. Start Cassandra with Docker

From the project root directory:

    docker compose up -d


You can verify that the container is running:

    docker ps

### Step 2. Enter Cassandra Shell

    docker exec -it cassandra-db cqlsh


Create the keyspace:

    CREATE KEYSPACE supply_chain
    WITH REPLICATION = {'class': 'SimpleStrategy', 'replication_factor': 1};


Create the shipments table:

    CREATE TABLE shipments (
        order_id double PRIMARY KEY,
        carrier text,
        cost_per_unit double,
        customer text,
        delay_flag boolean,
        efficiency_score double,
        is_vmi boolean,
        mode_dsc text,
        order_date text,
        origin_port text,
        plant_code text,
        product_id text,
        ship_cost double,
        total_cost double,
        tpt double,
        tpt_day_cnt double,
        utilization double
    );



### Step 3. Import the Cleaned CSV

Copy the file into the container:

    docker cp /Users/maykevin/Desktop/NS-finalproject/data/cassandra_ready_shipments.csv cassandra-db:/cassandra_ready_shipments.csv



Run COPY command inside cqlsh:

    COPY supply_chain.shipments (
        order_id,
        carrier,
        cost_per_unit,
        customer,
        delay_flag,
        efficiency_score,
        is_vmi,
        mode_dsc,
        order_date,
        origin_port,
        plant_code,
        product_id,
        ship_cost,
        total_cost,
        tpt,
        tpt_day_cnt,
        utilization
    )
    FROM '/cassandra_ready_shipments.csv'
    WITH HEADER = TRUE
    AND DELIMITER = ','
    AND NULL = 'NULL';

OR:

    COPY supply_chain.shipments FROM '/cassandra_ready_shipments.csv'
    WITH HEADER = TRUE
    AND DELIMITER = ',';

![Import Placeholder](images/import_success.png)



### Step 4. Install Python Requirements

In the project root:

    pip install -r requirements.txt


### Step 5. Start the Flask API

    python run-app.py


Flask will start at:

    http://127.0.0.1:5001/


![Flask Running Placeholder](images/flask_running.png)


### Step 6. Test the API in Postman

Examples:

    GET http://127.0.0.1:5001/api/v1/shipments/carrier/V444_1

    GET http://127.0.0.1:5001/api/v1/shipments/plant/PLANT12

    GET http://127.0.0.1:5001/api/v1/shipments/delayed

    GET http://127.0.0.1:5001/api/v1/shipments/mode-cost



