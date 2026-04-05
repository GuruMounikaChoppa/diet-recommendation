import sqlite3
import json
from datetime import datetime
import os
import pytz

class DietDatabase:
    def __init__(self, db_path='diet_system.db'):
        self.db_path = db_path
        self.init_database()
    
    def get_ist_time(self):
        """Get current time in IST"""
        ist = pytz.timezone('Asia/Kolkata')
        return datetime.now(ist)
    
    def init_database(self):
        """Initialize the database with all required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # User profiles table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_profiles (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                name TEXT,
                email TEXT,
                age INTEGER,
                gender TEXT,
                phone TEXT,
                weight REAL,
                height REAL,
                bmi REAL,
                bmi_category TEXT,
                activity_level TEXT,
                goal TEXT,
                dietary_notes TEXT,
                diet_plan TEXT,
                daily_calories_needed INTEGER,
                profile_completed BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Diet logs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS diet_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                meal_type TEXT NOT NULL,
                food_name TEXT NOT NULL,
                serving_size TEXT,
                calories REAL DEFAULT 0,
                protein REAL DEFAULT 0,
                carbs REAL DEFAULT 0,
                fats REAL DEFAULT 0,
                date DATE NOT NULL,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Exercise logs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS exercise_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                activity_type TEXT NOT NULL,
                duration_minutes INTEGER NOT NULL,
                calories_burned INTEGER DEFAULT 0,
                date DATE NOT NULL,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Water logs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS water_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                glasses INTEGER NOT NULL,
                ml INTEGER NOT NULL,
                date DATE NOT NULL,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # User daily tasks table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_daily_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                date DATE NOT NULL,
                task_type TEXT NOT NULL,
                task_id TEXT NOT NULL,
                task_name TEXT NOT NULL,
                task_data TEXT,
                completed BOOLEAN DEFAULT FALSE,
                completed_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id, date, task_id)
            )
        ''')
        
        # Daily reports table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                date DATE NOT NULL,
                total_calories_consumed REAL DEFAULT 0,
                total_protein REAL DEFAULT 0,
                total_carbs REAL DEFAULT 0,
                total_fats REAL DEFAULT 0,
                total_water_ml INTEGER DEFAULT 0,
                total_exercise_minutes INTEGER DEFAULT 0,
                total_calories_burned INTEGER DEFAULT 0,
                meals_completed INTEGER DEFAULT 0,
                exercise_sessions INTEGER DEFAULT 0,
                water_sessions INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id, date)
            )
        ''')
        
        # Daily water tasks table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_water_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                date DATE NOT NULL,
                task_id TEXT NOT NULL,
                time TEXT NOT NULL,
                glasses INTEGER NOT NULL,
                description TEXT,
                purpose TEXT,
                icon TEXT,
                completion_percent REAL DEFAULT 0,
                completed BOOLEAN DEFAULT FALSE,
                completed_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id, date, task_id)
            )
        ''')
        
        # Daily exercise tasks table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_exercise_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                date DATE NOT NULL,
                task_id TEXT NOT NULL,
                name TEXT NOT NULL,
                duration TEXT NOT NULL,
                calories INTEGER NOT NULL,
                type TEXT NOT NULL,
                icon TEXT,
                completion_percent REAL DEFAULT 0,
                completed BOOLEAN DEFAULT FALSE,
                completed_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id, date, task_id)
            )
        ''')
        
        conn.commit()
        conn.close()
        print(f"Database initialized at {self.db_path}")
    
    def get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def create_user(self, email, password, name):
        """Create a new user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('INSERT INTO users (email, password, name) VALUES (?, ?, ?)',
                         (email, password, name))
            user_id = cursor.lastrowid
            
            # Create empty profile
            cursor.execute('''
                INSERT INTO user_profiles (user_id, email, name) 
                VALUES (?, ?, ?)
            ''', (user_id, email, name))
            
            conn.commit()
            return user_id
        except sqlite3.IntegrityError:
            conn.close()
            return None
        finally:
            conn.close()
    
    def authenticate_user(self, email, password):
        """Authenticate user and return user data"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT id, email, password, name FROM users WHERE email = ?', (email,))
        user = cursor.fetchone()
        
        if user and user[2] == password:  # In production, use proper password hashing
            cursor.execute('SELECT * FROM user_profiles WHERE user_id = ?', (user[0],))
            profile = cursor.fetchone()
            
            conn.close()
            
            return {
                'id': user[0],
                'email': user[1],
                'name': user[3],
                'profile': self._dict_from_row(profile) if profile else None
            }
        else:
            conn.close()
            return None
    
    def update_user_profile(self, user_id, profile_data):
        """Update user profile"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Calculate BMI if weight and height provided
        bmi = None
        bmi_category = None
        if profile_data.get('weight') and profile_data.get('height'):
            height_m = profile_data['height'] / 100
            bmi = profile_data['weight'] / (height_m * height_m)
            
            if bmi < 18.5:
                bmi_category = 'underweight'
            elif bmi < 25:
                bmi_category = 'normal'
            elif bmi < 30:
                bmi_category = 'overweight'
            else:
                bmi_category = 'obese'
        
        # Calculate daily calories (simplified formula)
        daily_calories = 2000  # Default
        if bmi:
            if profile_data.get('goal') == 'weight_loss':
                daily_calories = int(daily_calories * 0.8)
            elif profile_data.get('goal') == 'muscle_gain':
                daily_calories = int(daily_calories * 1.2)
        
        cursor.execute('''
            UPDATE user_profiles SET 
                name = ?, age = ?, gender = ?, phone = ?, weight = ?, height = ?,
                bmi = ?, bmi_category = ?, activity_level = ?, goal = ?,
                dietary_notes = ?, diet_plan = ?, daily_calories_needed = ?,
                profile_completed = ?, updated_at = CURRENT_TIMESTAMP
            WHERE user_id = ?
        ''', (
            profile_data.get('name'), profile_data.get('age'), profile_data.get('gender'),
            profile_data.get('phone'), profile_data.get('weight'), profile_data.get('height'),
            bmi, bmi_category, profile_data.get('activity_level'), profile_data.get('goal'),
            profile_data.get('dietary_notes'), json.dumps(profile_data.get('diet_plan', {})),
            daily_calories, bool(profile_data.get('weight') and profile_data.get('height')),
            user_id
        ))
        
        conn.commit()
        conn.close()
    
    def log_meal(self, user_id, meal_data):
        """Log a meal for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO diet_logs 
            (user_id, meal_type, food_name, serving_size, calories, protein, carbs, fats, date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            user_id, meal_data['meal_type'], meal_data['food_name'],
            meal_data.get('serving_size', ''), meal_data.get('calories', 0),
            meal_data.get('protein', 0), meal_data.get('carbs', 0), meal_data.get('fats', 0),
            meal_data['date']
        ))
        
        conn.commit()
        conn.close()
    
    def get_meals_for_date(self, user_id, date):
        """Get all meals for a user on a specific date"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM diet_logs 
            WHERE user_id = ? AND date = ?
            ORDER BY completed_at DESC
        ''', (user_id, date))
        
        meals = [self._dict_from_row(row) for row in cursor.fetchall()]
        conn.close()
        return meals
    
    def log_exercise(self, user_id, exercise_data):
        """Log an exercise for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO exercise_logs 
            (user_id, activity_type, duration_minutes, calories_burned, date)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            user_id, exercise_data['activity_type'], exercise_data['duration_minutes'],
            exercise_data.get('calories_burned', 0), exercise_data['date']
        ))
        
        conn.commit()
        conn.close()
    
    def get_recent_exercises(self, user_id, days=7):
        """Get recent exercises for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM exercise_logs 
            WHERE user_id = ? AND date >= date('now', '-{} days')
            ORDER BY completed_at DESC
            LIMIT 10
        '''.format(days), (user_id,))
        
        exercises = [self._dict_from_row(row) for row in cursor.fetchall()]
        conn.close()
        return exercises
    
    def log_water(self, user_id, water_data):
        """Log water intake for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO water_logs 
            (user_id, glasses, ml, date)
            VALUES (?, ?, ?, ?)
        ''', (
            user_id, water_data['glasses'], water_data['ml'], water_data['date']
        ))
        
        conn.commit()
        conn.close()
    
    def get_water_for_date(self, user_id, date):
        """Get water intake for a user on a specific date"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT SUM(glasses), SUM(ml) FROM water_logs 
            WHERE user_id = ? AND date = ?
        ''', (user_id, date))
        
        result = cursor.fetchone()
        conn.close()
        
        return {
            'glasses': result[0] or 0,
            'ml': result[1] or 0
        }
    
    def save_daily_task(self, user_id, date, task_type, task_id, task_name, task_data):
        """Save a daily task for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO user_daily_tasks 
            (user_id, date, task_type, task_id, task_name, task_data)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, date, task_type, task_id, task_name, json.dumps(task_data)))
        
        conn.commit()
        conn.close()
    
    def complete_daily_task(self, user_id, date, task_id):
        """Mark a daily task as completed"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE user_daily_tasks 
            SET completed = TRUE, completed_at = CURRENT_TIMESTAMP
            WHERE user_id = ? AND date = ? AND task_id = ?
        ''', (user_id, date, task_id))
        
        conn.commit()
        conn.close()
    
    def get_daily_tasks(self, user_id, date):
        """Get all daily tasks for a user on a specific date"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM user_daily_tasks 
            WHERE user_id = ? AND date = ?
            ORDER BY task_type, task_name
        ''', (user_id, date))
        
        tasks = []
        for row in cursor.fetchall():
            task = self._dict_from_row(row)
            task['task_data'] = json.loads(task['task_data']) if task['task_data'] else {}
            tasks.append(task)
        
        conn.close()
        return tasks
    
    def get_all_users(self):
        """Get all users (for admin dashboard)"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT u.id, u.email, u.name, u.created_at,
                   p.age, p.gender, p.phone, p.weight, p.height, p.bmi,
                   p.activity_level, p.goal, p.daily_calories_needed,
                   p.profile_completed
            FROM users u
            LEFT JOIN user_profiles p ON u.id = p.user_id
            ORDER BY u.created_at DESC
        ''')
        
        users = []
        for row in cursor.fetchall():
            user = {
                'id': row[0],
                'email': row[1],
                'name': row[2],
                'created_at': row[3],
                'age': row[4],
                'gender': row[5],
                'phone': row[6],
                'weight': row[7],
                'height': row[8],
                'bmi': row[9],
                'activity_level': row[10],
                'goal': row[11],
                'daily_calories_needed': row[12],
                'has_diet_plan': bool(row[13])
            }
            users.append(user)
        
        conn.close()
        return users
    
    def _dict_from_row(self, row):
        """Convert sqlite3.Row to dictionary"""
        if hasattr(row, 'keys'):
            return dict(zip(row.keys(), row))
        else:
            # For regular tuples, use column names from cursor description
            # This is a fallback for when description is not available
            if hasattr(row, 'description'):
                columns = [desc[0] for desc in row.description]
                return dict(zip(columns, row))
            else:
                # Default column mapping for known tables
                if len(row) >= 8:  # diet_logs table
                    return {
                        'id': row[0], 'user_id': row[1], 'meal_type': row[2],
                        'food_name': row[3], 'serving_size': row[4], 'calories': row[5],
                        'protein': row[6], 'carbs': row[7], 'fats': row[8] if len(row) > 8 else 0,
                        'date': row[9] if len(row) > 9 else None, 'completed_at': row[10] if len(row) > 10 else None
                    }
                elif len(row) >= 6:  # exercise_logs table
                    return {
                        'id': row[0], 'user_id': row[1], 'activity_type': row[2],
                        'duration_minutes': row[3], 'calories_burned': row[4],
                        'date': row[5], 'completed_at': row[6] if len(row) > 6 else None
                    }
                else:
                    # Return as dict with numbered keys
                    return {f'col_{i}': val for i, val in enumerate(row)}
    
    def update_daily_report(self, user_id, date):
        """Update or create daily report for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Get today's meals
        cursor.execute('''
            SELECT 
                COUNT(*) as meals_count,
                COALESCE(SUM(calories), 0) as total_calories,
                COALESCE(SUM(protein), 0) as total_protein,
                COALESCE(SUM(carbs), 0) as total_carbs,
                COALESCE(SUM(fats), 0) as total_fats
            FROM diet_logs 
            WHERE user_id = ? AND date = ?
        ''', (user_id, date))
        
        meal_data = cursor.fetchone()
        
        # Get today's exercise
        cursor.execute('''
            SELECT 
                COUNT(*) as exercise_count,
                COALESCE(SUM(duration_minutes), 0) as total_minutes,
                COALESCE(SUM(calories_burned), 0) as total_calories_burned
            FROM exercise_logs 
            WHERE user_id = ? AND date = ?
        ''', (user_id, date))
        
        exercise_data = cursor.fetchone()
        
        # Get today's water
        cursor.execute('''
            SELECT 
                COUNT(*) as water_count,
                COALESCE(SUM(ml), 0) as total_ml
            FROM water_logs 
            WHERE user_id = ? AND date = ?
        ''', (user_id, date))
        
        water_data = cursor.fetchone()
        
        # Insert or update daily report
        cursor.execute('''
            INSERT OR REPLACE INTO daily_reports (
                user_id, date, total_calories_consumed, total_protein, total_carbs, total_fats,
                total_water_ml, total_exercise_minutes, total_calories_burned,
                meals_completed, exercise_sessions, water_sessions, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ''', (
            user_id, date,
            meal_data['total_calories'] if meal_data else 0,
            meal_data['total_protein'] if meal_data else 0,
            meal_data['total_carbs'] if meal_data else 0,
            meal_data['total_fats'] if meal_data else 0,
            water_data['total_ml'] if water_data else 0,
            exercise_data['total_minutes'] if exercise_data else 0,
            exercise_data['total_calories_burned'] if exercise_data else 0,
            meal_data['meals_count'] if meal_data else 0,
            exercise_data['exercise_count'] if exercise_data else 0,
            water_data['water_count'] if water_data else 0
        ))
        
        conn.commit()
        conn.close()
    
    def get_daily_reports(self, user_id, days=7):
        """Get daily reports for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM daily_reports 
            WHERE user_id = ? AND date >= date('now', '-{} days')
            ORDER BY date DESC
        '''.format(days), (user_id,))
        
        reports = []
        for row in cursor.fetchall():
            reports.append(self._dict_from_row(row))
        
        conn.close()
        return reports
    
    def get_daily_report(self, user_id, date):
        """Get daily report for a specific date"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM daily_reports 
            WHERE user_id = ? AND date = ?
        ''', (user_id, date))
        
        result = cursor.fetchone()
        conn.close()
        
        return self._dict_from_row(result) if result else None
    
    def get_user_profile(self, user_id):
        """Get user profile information"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT weight, bmi_category FROM user_profiles 
            WHERE user_id = ?
        ''', (user_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        return self._dict_from_row(result) if result else None
    
    def generate_personalized_water(self, weight, bmi_category):
        """Generate water intake plan based on user's weight and BMI"""
        
        # Base water calculation: 35ml per kg of body weight
        base_water_ml = weight * 35 if weight else 2000
        
        # Adjust based on BMI category
        if bmi_category == 'underweight':
            base_water_ml = int(base_water_ml * 1.1)  # More water for underweight
        elif bmi_category == 'overweight':
            base_water_ml = int(base_water_ml * 1.2)  # More water for overweight
        elif bmi_category == 'obese':
            base_water_ml = int(base_water_ml * 1.3)  # Even more water for obese
        
        # Convert to glasses (250ml per glass)
        water_glasses = max(6, round(base_water_ml / 250))
        
        # Create schedule throughout the day
        schedule = [
            {
                'id': 'water_morning',
                'time': '08:00',
                'glasses': 2,
                'description': 'Morning hydration',
                'purpose': 'Start your day hydrated',
                'icon': '🌅'
            },
            {
                'id': 'water_midday',
                'time': '12:00', 
                'glasses': 2,
                'description': 'Lunch time',
                'purpose': 'Midday hydration boost',
                'icon': '☀️'
            },
            {
                'id': 'water_afternoon',
                'time': '16:00',
                'glasses': 1,
                'description': 'Afternoon hydration',
                'purpose': 'Afternoon refreshment',
                'icon': '🌤'
            },
            {
                'id': 'water_evening',
                'time': '20:00',
                'glasses': water_glasses - 5,  # Remaining glasses
                'description': 'Evening hydration',
                'purpose': 'Evening wind-down',
                'icon': '🌙'
            }
        ]
        
        return {
            'total_glasses': water_glasses,
            'total_ml': water_glasses * 250,
            'schedule': schedule
        }
    
    def generate_daily_water_tasks(self, user_id, date):
        """Generate water tasks for a user for a specific date"""
        # Check if tasks already exist for this date
        existing_tasks = self.get_daily_water_tasks(user_id, date)
        if existing_tasks:
            # Tasks already exist, return water plan with existing tasks
            profile = self.get_user_profile(user_id)
            if profile:
                water_plan = self.generate_personalized_water(profile['weight'], profile['bmi_category'])
            else:
                water_plan = {
                    'total_glasses': 8,
                    'total_ml': 2000,
                    'schedule': existing_tasks
                }
            return water_plan
        
        # Get user profile to calculate personalized water plan
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT weight, bmi_category FROM user_profiles 
            WHERE user_id = ?
        ''', (user_id,))
        
        profile = cursor.fetchone()
        conn.close()
        
        if not profile:
            # Default water plan if no profile
            water_plan = {
                'total_glasses': 8,
                'total_ml': 2000,
                'schedule': [
                    {
                        'id': 'water_morning', 'time': '08:00', 'glasses': 2, 
                        'description': 'Morning hydration', 'purpose': 'Start your day hydrated', 'icon': '🌅'
                    },
                    {
                        'id': 'water_midday', 'time': '12:00', 'glasses': 2, 
                        'description': 'Lunch time', 'purpose': 'Midday hydration boost', 'icon': '☀️'
                    },
                    {
                        'id': 'water_afternoon', 'time': '16:00', 'glasses': 2, 
                        'description': 'Afternoon hydration', 'purpose': 'Afternoon refreshment', 'icon': '🌤'
                    },
                    {
                        'id': 'water_evening', 'time': '20:00', 'glasses': 2, 
                        'description': 'Evening hydration', 'purpose': 'Evening wind-down', 'icon': '🌙'
                    }
                ]
            }
        else:
            return water_plan
    
    def get_daily_water_tasks(self, user_id, date):
        """Get water tasks for a user for a specific date"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM daily_water_tasks 
            WHERE user_id = ? AND date = ?
            ORDER BY time
        ''', (user_id, date))
        
        tasks = []
        for row in cursor.fetchall():
            tasks.append(self._dict_from_row(row))
        
        conn.close()
        return tasks
    
    def update_water_task_completion(self, user_id, date, task_id, completion_percent):
        """Update water task completion percentage"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE daily_water_tasks 
            SET completion_percent = ?, completed = ?, completed_at = ?
            WHERE user_id = ? AND date = ? AND task_id = ?
        ''', (
            completion_percent, 
            completion_percent >= 100, 
            self.get_ist_time().isoformat() if completion_percent >= 100 else None,
            user_id, date, task_id
        ))
        
        conn.commit()
        conn.close()
    
    def calculate_water_summary(self, user_id, date):
        """Calculate water summary for a user for a specific date"""
        tasks = self.get_daily_water_tasks(user_id, date)
        
        if not tasks:
            return {
                'total_tasks': 0,
                'completed_tasks': 0,
                'total_glasses': 0,
                'effective_ml': 0,
                'goal_ml': 2000,
                'compliance_score': 0
            }
        
        total_glasses = sum(task['glasses'] for task in tasks)
        completed_tasks = sum(1 for task in tasks if task['completed'])
        effective_ml = sum(
            task['glasses'] * 250 * (task['completion_percent'] / 100.0) 
            for task in tasks
        )
        compliance_score = (
            sum(task['completion_percent'] for task in tasks) / len(tasks) 
            if tasks else 0
        )
        
        return {
            'total_tasks': len(tasks),
            'completed_tasks': completed_tasks,
            'total_glasses': total_glasses,
            'effective_ml': effective_ml,
            'goal_ml': total_glasses * 250,
            'compliance_score': round(compliance_score, 1)
        }
    
    def generate_daily_exercise_tasks(self, user_id, date):
        """Generate exercise tasks for a user for a specific date"""
        # Check if tasks already exist for this date
        existing_tasks = self.get_daily_exercise_tasks(user_id, date)
        if existing_tasks:
            return existing_tasks
        
        # Generate default exercise tasks
        exercises = [
            {
                'id': 'exercise_0',
                'name': 'Walking',
                'duration': '30 min',
                'calories': 150,
                'type': 'cardio',
                'icon': '🚶'
            },
            {
                'id': 'exercise_1',
                'name': 'Push-ups',
                'duration': '15 min',
                'calories': 100,
                'type': 'strength',
                'icon': '💪'
            }
        ]
        
        # Insert tasks
        conn = self.get_connection()
        cursor = conn.cursor()
        
        for exercise in exercises:
            cursor.execute('''
                INSERT OR IGNORE INTO daily_exercise_tasks 
                (user_id, date, task_id, name, duration, calories, type, icon)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, date, exercise['id'], exercise['name'], exercise['duration'], 
                   exercise['calories'], exercise['type'], exercise['icon']))
        
        conn.commit()
        conn.close()
        
        return exercises
    
    def get_daily_exercise_tasks(self, user_id, date):
        """Get exercise tasks for a user for a specific date"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM daily_exercise_tasks 
            WHERE user_id = ? AND date = ?
            ORDER BY id
        ''', (user_id, date))
        
        tasks = []
        for row in cursor.fetchall():
            tasks.append(self._dict_from_row(row))
        
        conn.close()
        return tasks
    
    def update_exercise_task_completion(self, user_id, date, task_id, completion_percent):
        """Update exercise task completion percentage"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE daily_exercise_tasks 
            SET completion_percent = ?, completed = ?, completed_at = ?
            WHERE user_id = ? AND date = ? AND task_id = ?
        ''', (
            completion_percent, 
            completion_percent >= 100, 
            self.get_ist_time().isoformat() if completion_percent >= 100 else None,
            user_id, date, task_id
        ))
        
        conn.commit()
        conn.close()
    
    def calculate_exercise_summary(self, user_id, date):
        """Calculate exercise summary for a user for a specific date"""
        tasks = self.get_daily_exercise_tasks(user_id, date)
        
        if not tasks:
            return {
                'total_tasks': 0,
                'completed_tasks': 0,
                'effective_minutes': 0,
                'effective_calories': 0,
                'compliance_score': 0
            }
        
        total_tasks = len(tasks)
        completed_tasks = sum(1 for task in tasks if task['completed'])
        effective_minutes = sum(
            int(task['duration'].split(' ')[0]) * (task['completion_percent'] / 100.0) 
            for task in tasks
        )
        effective_calories = sum(
            task['calories'] * (task['completion_percent'] / 100.0) 
            for task in tasks
        )
        compliance_score = (
            sum(task['completion_percent'] for task in tasks) / len(tasks) 
            if tasks else 0
        )
        
        return {
            'total_tasks': len(tasks),
            'completed_tasks': completed_tasks,
            'effective_minutes': round(effective_minutes, 1),
            'effective_calories': round(effective_calories, 1),
            'compliance_score': round(compliance_score, 1)
        }

    def delete_meal(self, user_id, meal_id):
        """Delete a specific meal for a user"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                DELETE FROM diet_logs 
                WHERE id = ? AND user_id = ?
            ''', (meal_id, user_id))
            
            conn.commit()
            rows_affected = cursor.rowcount
            conn.close()
            
            print(f"Delete meal attempt: user_id={user_id}, meal_id={meal_id}, rows_affected={rows_affected}")
            return rows_affected > 0
        except Exception as e:
            print(f"Error deleting meal: {e}")
            return False

# Initialize database
if __name__ == "__main__":
    db = DietDatabase()
    print("Database setup complete!")
    print(f"Database file: {os.path.abspath(db.db_path)}")
