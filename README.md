# IoV EdgeChain: Blockchain-Enabled Edge Computing System

A Django-based simulation platform for Internet of Vehicles (IoV) integrating DDQN-based task offloading and PBFT blockchain consensus.

## 🚀 Quick Installation Guide

Follow these steps to set up the project on a new laptop:

### 1. Create and Activate Virtual Environment
```powershell
python -m venv venv
venv\Scripts\activate
```

### 2. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 3. Database Setup (MySQL)
1. Ensure you have **MySQL Server** installed and running.
2. Log into MySQL and create the database:
   ```sql
   CREATE DATABASE iov_db;
   ```
3. Update database credentials in `edge_project/settings.py` (USER, PASSWORD, HOST, PORT) if they differ from the defaults:
   - USER: `root`
   - PASSWORD: `Root`

### 4. Database Migrations
```powershell
python manage.py makemigrations
python manage.py migrate
```
python manage.py createsuperuser

### 5. Run the Application
```powershell
python manage.py runserver
```
Visit `http://127.0.0.1:8000/` in your browser.

---

## 🛠️ Simulation Features

- **Admin Dashboard**: Accessible at `/admin-panel/`.
- **Live Vehicle Simulation**: Use the **"Start Simulation"** button on the Admin Dashboard to trigger real-time vehicle movement and DDQN graph data.
- **REST API**: Send data externally using `POST /vehicles/api/send-data/`.
 - **Device Simulator**: Run `python scripts/iov_device_simulator.py`
