# Medicare Reception System

A Django-based web application for managing hospital reception tasks, including appointment booking, doctor management, and patient handling.

## Features

*   **Dashboard**: Comprehensive overview of appointments (Today's, Upcoming, Past), active doctors, and patient statistics.
*   **Appointment Management**:
    *   Book appointments with a user-friendly interface.
    *   **Smart Validation**: Booking restricted to a 30-day window from the current date.
    *   **Real-time Availability**: Integrated FullCalendar View to see doctor's available slots.
    *   **Conflict Detection**: Prevents double-booking and enforces daily limits per doctor.
    *   Appointment Updates & Cancellation.
*   **Doctor Management**:
    *   Add/Remove doctors.
    *   Manage detailed profiles including specializations and photos.
    *   **Availability Scheduling**: Set recurring weekly schedules or specific date availability.
*   **Notifications**: Automated email confirmations sent to both Patient and Doctor upon booking.
*   **Search**: Efficient search functionality for doctors and patients.
*   **Secure Access**: Role-based access control (Staff/superuser login required).

## Tech Stack

*   **Backend**: Django (Python)
*   **Database**: SQLite (Default)
*   **Frontend**: HTML, CSS (Bootstrap 5), JavaScript
*   **External Libraries**:
    *   `FullCalendar` (for interactive calendar)
    *   `python-dotenv` (for environment variable management)

## Installation

1.  **Clone the repository**
    ```bash
    git clone https://github.com/maneeshsshetty/medicare-Reception.git
    cd medicare-Reception
    ```

2.  **Create and activate a virtual environment**
    ```bash
    python -m venv env
    # Windows
    .\env\Scripts\activate
    # Linux/Mac
    source env/bin/activate
    ```

3.  **Install dependencies**
    ```bash
    pip install django python-dotenv pillow
    ```

4.  **Environment Configuration**
    Create a `.env` file in the `app` directory (where `manage.py` is located) and add your email credentials for notifications:
    ```ini
    EMAIL_HOST_USER=your_email@gmail.com
    EMAIL_HOST_PASSWORD=your_app_password
    ```

5.  **Run Migrations**
    ```bash
    cd app
    python manage.py migrate
    ```

6.  **Create a Superuser**
    ```bash
    python manage.py createsuperuser
    ```

7.  **Run the Server**
    ```bash
    python manage.py runserver
    ```

## Usage

1.  Log in using your superuser/staff credentials.
2.  Navigate to the **Dashboard** to see an overview.
3.  Go to **Doctors** -> **Add Doctor** to onboard new medical staff.
4.  Set up **Availability** for the doctor (Weekly or Specific Dates).
5.  Go to **Book Appointment** to schedule visits for patients.

## License

This project is open-source and available under the MIT License.
