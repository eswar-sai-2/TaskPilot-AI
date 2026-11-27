# 🚀 TaskPilot AI

**TaskPilot AI** is an AI-powered productivity application designed to help users organize their tasks, manage their daily activities and plan their work more efficiently.

Built using Python and Flet, the application combines task management with AI-powered assistance and daily planning. It uses Supabase for authentication and cloud data storage, and Google Gemini AI for intelligent assistance.

---

## 📱 Download the App

Download the Android APK and install it on your Android device.

**APK Download:** [`release/TaskPilot-AI.apk`](release/TaskPilot-AI.apk)

> Download the APK to your Android phone and install it. If Android asks for permission to install apps from unknown sources, allow it for the installation process.

---

## ✨ Features

### 🔐 Authentication
- User signup and login using email and password.
- Supabase authentication.
- Persistent login sessions.
- Secure logout.

### 📊 Dashboard
- View task statistics.
- Track completed and pending tasks.
- Monitor daily productivity.

### 📝 Task Management
- Create, edit and delete tasks.
- Mark tasks as completed or reopen them.
- Set task priorities.
- Organize tasks using categories.
- Add due dates and times.
- Set task duration.
- Search tasks.
- Filter and sort tasks.

### 🤖 AI Assistant
- Ask AI questions related to productivity and task management.
- Receive AI-powered suggestions.
- Get assistance using task-related context.
- Chat history is stored for the user.
- AI responses do not automatically modify tasks.

### 📅 AI Planner
- Generate daily plans using AI.
- Organize tasks into a daily schedule.
- Prioritize activities.
- Save generated plans to your account.

### 📋 AI Task Extraction
- Convert natural-language descriptions into structured tasks.
- Review extracted task details.
- Edit task details before saving.
- Tasks are saved only after user confirmation.

### 🎨 User Interface
- Clean and simple interface.
- Light and dark themes.
- Designed for Android devices.

---

## 🛠️ Technologies Used

| Technology                         |      Purpose                                    |
|---                                 |---                                              |
| Python                             |      Application logic and backend interaction  |
| Flet                               |      User interface and application development |
| Flutter                            |      Android application build                  |
| Supabase Auth                      |      User authentication                        |
| Supabase PostgreSQL                |      Cloud database                             |
| Supabase Row Level Security (RLS)  |      Database access control                    |
| Supabase Edge Functions            |      Server-side AI integration                 |
| Google Gemini AI                   |      AI Assistant and planning                  |
| HTTPX                              |      HTTP requests and API communication        |
| Git & GitHub                       |      Version control and project hosting        |

---

## 🏗️ How the Application Works

### 1. User Authentication
Users create an account or log in using their email and password.

Supabase Auth manages authentication and user sessions.

### 2. Task Management
Authenticated users can create, update, delete, complete and organize their tasks.

Task data is stored in the Supabase database.

### 3. AI Integration
The application sends AI-related requests to a Supabase Edge Function.

The Edge Function communicates with Google Gemini AI and returns the generated response to the application.

### 4. AI Planning
The AI Planner uses task information to generate a structured daily plan.

Users can review and save their plans.

### 5. Data Storage
Task and planning data are stored in Supabase.

Database access is configured using Row Level Security policies to restrict access to user-owned records.

---

## 🧩 Architecture

```text
                 TaskPilot AI
                      |
                Python + Flet
                      |
          ---------------------------
          |                         |
     Supabase Auth              Task Database
          |                         |
          |                    PostgreSQL
          |
     Supabase Edge Function
          |
      Google Gemini AI
          |
   AI Assistant / AI Planner
```

---

## 📂 Project Structure

```text
TaskPilot-AI/
│
├── src/                     # Application source code
├── supabase/                 # Supabase configuration and functions
├── tests/                    # Automated tests
├── docs/                     # Project documentation
├── release/
│   └── TaskPilot-AI.apk      # Android APK
├── .env.example              # Example environment configuration
├── .gitignore                # Git ignore rules
├── pyproject.toml             # Project configuration
├── requirements.txt            # Python dependencies
└── README.md                   # Project documentation
```

---

## ⚙️ Development Setup

### Prerequisites

- Python
- Flet
- Flutter
- Android SDK
- Java JDK
- Supabase account

### 1. Clone the repository

```bash
git clone https://github.com/eswar-sai-2/TaskPilot-AI.git
```

```bash
cd TaskPilot-AI
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the virtual environment

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Supabase

Configure the required Supabase client settings according to the project's configuration.

The application uses Supabase for authentication and cloud data management.

### 6. Configure Gemini AI

The Gemini API key is configured as a secret in the Supabase Edge Function environment.

The API key is not stored directly in the Android application.

---

## 📱 Building the Android APK

This project uses Flet to build the Android application.

Run the following command:

```powershell
.\.venv\Scripts\flet.exe build apk --bundle-id dev.eswars.taskpilot --arch arm64-v8a
```

After the build completes, the APK is generated in the build output directory.

---

## 🔒 Security

- Supabase authentication is used to manage user accounts.
- Database access is controlled using Row Level Security policies.
- Gemini API integration is handled through a Supabase Edge Function.
- API secrets should not be committed to GitHub.
- Environment files and signing credentials are excluded from version control.

---

## 🔮 Future Improvements

- Notifications and reminders.
- Improved AI planning.
- More productivity analytics.
- Additional task organization options.
- Further UI improvements.

---

## 👨‍💻 Developer

**Sai Eswar**

B.Tech – Artificial Intelligence and Machine Learning

Aditya University

---

## 📌 Project Status

**Version 1.0.0**

TaskPilot AI is a working Android application developed as a personal project to explore application development, cloud integration, AI-powered productivity features and Android deployment.

---