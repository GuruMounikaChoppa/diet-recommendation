"""
Database-Enabled Diet Recommendation System
This version replaces in-memory storage with SQLite database
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import jwt
import hashlib
from datetime import datetime, timedelta
import pytz
from database import DietDatabase
from diet_engine import DietRecommendationSystem
import json

app = Flask(__name__)
CORS(app)
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'

# Initialize database
db = DietDatabase()
diet_system = DietRecommendationSystem()

# Helper functions
def get_ist_time():
    """Get current time in IST"""
    ist = pytz.timezone('Asia/Kolkata')
    return datetime.now(ist)

def hash_password(password):
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def generate_token(user_id):
    """Generate JWT token for user"""
    payload = {
        'user_id': str(user_id),
        'exp': get_ist_time() + timedelta(days=7)
    }
    try:
        token = jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')
        return token
    except Exception as e:
        raise e

def verify_token(token):
    """Verify JWT token"""
    try:
        payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
        return payload['user_id']
    except:
        return None

# Authentication routes
@app.route('/api/auth/login', methods=['POST'])
def login():
    """Login user with database"""
    try:
        data = request.get_json()
        
        email = data.get('email', '').strip().lower()
        password = data.get('password', '').strip()
        
        if not email or not password:
            return jsonify({'error': 'Email and password are required'}), 400
        
        # Authenticate user from database
        auth_result = db.authenticate_user(email, password)
        
        if not auth_result:
            return jsonify({'error': 'Invalid email or password'}), 401
        
        user_id = auth_result['id']
        token = generate_token(user_id)
        
        # Get complete user profile
        profile = auth_result.get('profile', {})
        
        # Get user's complete data
        conn = db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT u.id, u.email, u.name, u.created_at,
                   p.age, p.gender, p.phone, p.weight, p.height, p.bmi,
                   p.bmi_category, p.activity_level, p.goal, p.dietary_notes,
                   p.diet_plan, p.daily_calories_needed, p.profile_completed
            FROM users u
            LEFT JOIN user_profiles p ON u.id = p.user_id
            WHERE u.id = ?
        ''', (int(user_id),))
        
        result = cursor.fetchone()
        
        # Get recent exercise
        try:
            recent_exercise = db.get_recent_exercises(int(user_id), 7)
        except Exception as e:
            print(f"Error getting recent exercises: {e}")
            recent_exercise = []
        
        # Format recent exercise for frontend
        formatted_exercise = []
        for exercise in recent_exercise:
            formatted_exercise.append({
                'id': exercise['id'],
                'activity_type': exercise['activity_type'],
                'duration_minutes': exercise['duration_minutes'],
                'calories_burned': exercise['calories_burned'],
                'date': exercise['date'],
                'completed_at': exercise['completed_at']
            })
        
        # Get today's water intake
        try:
            today = get_ist_time().date().isoformat()
            water_data = db.get_water_for_date(int(user_id), today)
        except Exception as e:
            print(f"Error getting water data: {e}")
            water_data = {'ml': 0}
        
        # Get today's meals
        try:
            today_meals = db.get_meals_for_date(int(user_id), today)
        except Exception as e:
            print(f"Error getting meals data: {e}")
            today_meals = []
        
        # Format meals for frontend with IDs
        formatted_meals = []
        for meal in today_meals:
            formatted_meals.append({
                'id': meal['id'],
                'meal_type': meal['meal_type'],
                'food_name': meal['food_name'],
                'serving_size': meal['serving_size'],
                'calories': meal['calories'],
                'protein': meal['protein'],
                'carbs': meal['carbs'],
                'fats': meal['fats'],
                'date': meal['date'],
                'completed_at': meal['completed_at']
            })
        
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Login successful',
            'token': token,
            'user': {
                'id': result['id'] if result else user_id,
                'name': result['name'] if result else auth_result['name'],
                'email': auth_result['email'],
                'age': result['age'] if result else None,
                'gender': result['gender'] if result else None,
                'phone': result['phone'] if result else None,
                'weight': result['weight'] if result else None,
                'height': result['height'] if result else None,
                'bmi': result['bmi'] if result else None,
                'activity_level': result['activity_level'] if result else None,
                'goal': result['goal'] if result else None,
                'dietary_notes': result['dietary_notes'] if result else None,
                'diet_plan': json.loads(result['diet_plan']) if result and result['diet_plan'] else {},
                'daily_calories_needed': result['daily_calories_needed'] if result else None,
                'profile_completed': bool(result['weight'] and result['height']) if result else False
            },
            'recent_exercise': formatted_exercise,
            'water_today_ml': water_data['ml'],
            'water_goal_ml': 2000,  # Default goal
            'meals': formatted_meals
        })
        
    except Exception as e:
        print(f"Login error details: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Login failed: {str(e)}'}), 500

@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register new user with database"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['name', 'email', 'password', 'age', 'gender']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        # Create user
        user_id = db.create_user(data['email'], data['password'], data['name'])
        
        if not user_id:
            return jsonify({'error': 'User with this email already exists'}), 400
        
        # Create profile
        profile_data = {
            'name': data['name'],
            'email': data['email'],
            'age': data['age'],
            'gender': data['gender'],
            'phone': data.get('phone', ''),
            'weight': None,
            'height': None,
            'activity_level': 'moderate',
            'goal': 'maintenance',
            'dietary_notes': '',
            'diet_plan': {}
        }
        
        db.update_user_profile(user_id, profile_data)
        
        # Generate token
        token = generate_token(user_id)
        
        return jsonify({
            'success': True,
            'message': 'Registration successful',
            'token': token,
            'user': {
                'id': user_id,
                'name': data['name'],
                'email': data['email']
            }
        })
        
    except Exception as e:
        return jsonify({'error': f'Registration failed: {str(e)}'}), 500

@app.route('/api/auth/profile', methods=['GET'])
def get_profile():
    """Get user profile from database"""
    try:
        token = request.headers.get('Authorization')
        if not token or not token.startswith('Bearer '):
            return jsonify({'error': 'Authorization token required'}), 401
        
        token = token.replace('Bearer ', '')
        user_id = verify_token(token)
        
        if not user_id:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        # Get user profile from database
        auth_result = db.authenticate_user(request.headers.get('X-Email', ''), '')
        
        # For now, let's get profile directly
        conn = db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT u.id, u.email, u.name, u.created_at,
                   p.age, p.gender, p.phone, p.weight, p.height, p.bmi,
                   p.bmi_category, p.activity_level, p.goal, p.dietary_notes,
                   p.diet_plan, p.daily_calories_needed, p.profile_completed
            FROM users u
            LEFT JOIN user_profiles p ON u.id = p.user_id
            WHERE u.id = ?
        ''', (int(user_id),))
        
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            return jsonify({'error': 'User profile not found'}), 404
        
        profile = {
            'id': result[0],
            'email': result[1],
            'name': result[2],
            'age': result[4],
            'gender': result[5],
            'phone': result[6],
            'weight': result[7],
            'height': result[8],
            'bmi': result[9],
            'bmi_category': result[10],
            'activity_level': result[11],
            'goal': result[12],
            'dietary_notes': result[13],
            'diet_plan': json.loads(result[14]) if result[14] else {},
            'daily_calories_needed': result[15],
            'profile_completed': bool(result[16])
        }
        
        # Get recent exercise
        recent_exercise = db.get_recent_exercises(int(user_id), 7)
        
        # Format recent exercise for frontend
        formatted_exercise = []
        for exercise in recent_exercise:
            formatted_exercise.append({
                'id': exercise['id'],
                'activity_type': exercise['activity_type'],
                'duration_minutes': exercise['duration_minutes'],
                'calories_burned': exercise['calories_burned'],
                'date': exercise['date'],
                'completed_at': exercise['completed_at']
            })
        
        # Get today's water intake
        today = get_ist_time().date().isoformat()
        water_data = db.get_water_for_date(int(user_id), today)
        
        # Get today's meals
        today_meals = db.get_meals_for_date(int(user_id), today)
        
        # Format meals for frontend with IDs
        formatted_meals = []
        for meal in today_meals:
            formatted_meals.append({
                'id': meal['id'],
                'meal_type': meal['meal_type'],
                'food_name': meal['food_name'],
                'serving_size': meal['serving_size'],
                'calories': meal['calories'],
                'protein': meal['protein'],
                'carbs': meal['carbs'],
                'fats': meal['fats'],
                'date': meal['date'],
                'completed_at': meal['completed_at']
            })
        
        return jsonify({
            'success': True,
            'user': profile,
            'profile': profile,
            'recent_exercise': formatted_exercise,
            'water_today_ml': water_data['ml'],
            'water_goal_ml': 2000,  # Default goal
            'meals': formatted_meals
        })
        
    except Exception as e:
        return jsonify({'error': f'Profile fetch failed: {str(e)}'}), 500

@app.route('/api/save-profile', methods=['POST'])
def save_profile():
    """Save user profile and generate diet recommendations"""
    try:
        token = request.headers.get('Authorization')
        if not token or not token.startswith('Bearer '):
            return jsonify({'error': 'Authorization token required'}), 401
        
        token = token.replace('Bearer ', '')
        user_id = verify_token(token)
        
        if not user_id:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        data = request.get_json()
        
        # Calculate BMI
        weight = data.get('weight')
        height = data.get('height')
        bmi = None
        bmi_category = None
        
        if height > 0:
            bmi = weight / ((height / 100) ** 2)
            bmi = round(bmi, 1)
            
            # Determine BMI category
            if bmi < 18.5:
                bmi_category = 'underweight'
            elif bmi < 25:
                bmi_category = 'normal'
            elif bmi < 30:
                bmi_category = 'overweight'
            else:
                bmi_category = 'obese'
        else:
            bmi = 0
            bmi_category = 'normal'
        
        # Generate diet recommendations
        recommendations = diet_system.get_dynamic_diet_plan(
            weight=weight,
            height=height,
            age=data.get('age'),
            gender=data.get('gender'),
            activity_level=data.get('activityLevel'),
            goal=data.get('goal')
        )
        
        # Update user profile in database
        profile_data = {
            'weight': weight,
            'height': height,
            'age': data.get('age'),
            'gender': data.get('gender'),
            'activity_level': data.get('activityLevel'),
            'goal': data.get('goal'),
            'dietary_notes': data.get('dietaryNotes', ''),
            'bmi': bmi,
            'bmi_category': bmi_category,
            'daily_calories_needed': recommendations.get('estimated_weekly_calories_burned', 2000) // 7  # Rough estimate
        }
        
        db.update_user_profile(int(user_id), profile_data)
        
        return jsonify({
            'success': True,
            'message': 'Profile saved and recommendations generated',
            'recommendation': recommendations
        })
        
    except Exception as e:
        return jsonify({'error': f'Failed to save profile: {str(e)}'}), 500

# Food nutrition endpoint
@app.route('/api/foods/nutrition', methods=['GET'])
def get_food_nutrition():
    """Get nutrition information for a food"""
    try:
        food_name = request.args.get('food', '').lower().strip()
        serving_size = request.args.get('serving', 100, type=int)
        
        if not food_name:
            return jsonify({'error': 'Food name is required'}), 400
        
        # Food database with nutrition per 100g
        food_database = {
            'rice': {'calories': 130, 'protein': 2.7, 'carbs': 28, 'fats': 0.3},
            'oats': {'calories': 389, 'protein': 16.9, 'carbs': 66.3, 'fats': 6.9},
            'apple': {'calories': 95, 'protein': 0.5, 'carbs': 25, 'fats': 0.3},
            'dragon fruit smoothie': {'calories': 60, 'protein': 1.2, 'carbs': 14, 'fats': 0.5},
            'chapati': {'calories': 104, 'protein': 3.0, 'carbs': 18.0, 'fats': 1.5},
            'dal': {'calories': 116, 'protein': 8.0, 'carbs': 20.0, 'fats': 0.5},
            'samosa': {'calories': 262, 'protein': 4.0, 'carbs': 24.0, 'fats': 16.0},
            'paneer tikka': {'calories': 265, 'protein': 18.0, 'carbs': 8.0, 'fats': 20.0},
            'butter chicken': {'calories': 238, 'protein': 27.0, 'carbs': 3.0, 'fats': 14.0},
            'idli': {'calories': 112, 'protein': 4.0, 'carbs': 18.0, 'fats': 3.0},
            'dosa': {'calories': 133, 'protein': 2.6, 'carbs': 25.0, 'fats': 2.7},
            'sambhar': {'calories': 87, 'protein': 2.5, 'carbs': 13.0, 'fats': 3.0},
            'chicken breast': {'calories': 165, 'protein': 31.0, 'carbs': 0.0, 'fats': 3.6},
            'egg': {'calories': 155, 'protein': 13.0, 'carbs': 1.1, 'fats': 11.0},
            'banana': {'calories': 89, 'protein': 1.1, 'carbs': 23.0, 'fats': 0.3},
            'milk': {'calories': 42, 'protein': 3.4, 'carbs': 5.0, 'fats': 1.0},
            'bread': {'calories': 265, 'protein': 9.0, 'carbs': 49.0, 'fats': 3.2},
            'yogurt': {'calories': 59, 'protein': 10.0, 'carbs': 3.6, 'fats': 0.4},
            'aloo paratha': {'calories': 208, 'protein': 3.0, 'carbs': 32.0, 'fats': 8.0},
            'rajma': {'calories': 140, 'protein': 9.0, 'carbs': 20.0, 'fats': 4.0},
            'vegetable curry': {'calories': 95, 'protein': 3.0, 'carbs': 12.0, 'fats': 4.0},
            'salad': {'calories': 17, 'protein': 1.4, 'carbs': 3.0, 'fats': 0.2},
            'orange': {'calories': 47, 'protein': 0.9, 'carbs': 12.0, 'fats': 0.1},
            'tea': {'calories': 2, 'protein': 0.0, 'carbs': 0.5, 'fats': 0.0},
            'coffee': {'calories': 1, 'protein': 0.1, 'carbs': 0.0, 'fats': 0.0}
        }
        
        # Find the food in database
        nutrition = food_database.get(food_name)
        
        if not nutrition:
            # Return default values for unknown foods
            nutrition = {'calories': 100, 'protein': 2.0, 'carbs': 20.0, 'fats': 1.0}
        
        # Scale nutrition based on serving size
        scaled_nutrition = {
            'calories': round(nutrition['calories'] * serving_size / 100),
            'protein': round(nutrition['protein'] * serving_size / 100, 1),
            'carbs': round(nutrition['carbs'] * serving_size / 100, 1),
            'fats': round(nutrition['fats'] * serving_size / 100, 1)
        }
        
        return jsonify({
            'success': True,
            'food': food_name,
            'serving_size': serving_size,
            'nutrition': scaled_nutrition
        })
        
    except Exception as e:
        return jsonify({'error': f'Nutrition lookup failed: {str(e)}'}), 500

# Food search endpoint
@app.route('/api/foods/search', methods=['GET'])
def search_foods():
    """Search for foods in the database"""
    try:
        query = request.args.get('q', '').lower().strip()
        
        if not query:
            return jsonify({'error': 'Search query is required'}), 400
        
        food_database = [
            'rice', 'chapati', 'dal', 'samosa', 'paneer tikka', 'butter chicken',
            'idli', 'dosa', 'sambhar', 'chicken breast', 'egg', 'banana', 'apple',
            'milk', 'bread', 'yogurt', 'aloo paratha', 'rajma', 'vegetable curry',
            'salad', 'orange', 'tea', 'coffee'
        ]
        
        # Find foods that match the query
        suggestions = [food for food in food_database if query in food]
        
        return jsonify({
            'success': True,
            'query': query,
            'suggestions': suggestions
        })
        
    except Exception as e:
        return jsonify({'error': f'Food search failed: {str(e)}'}), 500

# Diet logging routes
@app.route('/api/diet-log', methods=['GET', 'POST'])
def diet_log():
    """Handle diet logging with database"""
    try:
        token = request.headers.get('Authorization')
        if not token or not token.startswith('Bearer '):
            return jsonify({'error': 'Authorization token required'}), 401
        
        token = token.replace('Bearer ', '')
        user_id = verify_token(token)
        
        if not user_id:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        if request.method == 'GET':
            # Get meals for date
            date = request.args.get('date', get_ist_time().date().isoformat())
            meals = db.get_meals_for_date(int(user_id), date)
            
            # Format meals with IDs
            formatted_meals = []
            for meal in meals:
                formatted_meals.append({
                    'id': meal['id'],
                    'meal_type': meal['meal_type'],
                    'food_name': meal['food_name'],
                    'serving_size': meal['serving_size'],
                    'calories': meal['calories'],
                    'protein': meal['protein'],
                    'carbs': meal['carbs'],
                    'fats': meal['fats'],
                    'date': meal['date'],
                    'completed_at': meal['completed_at']
                })
            
            return jsonify({
                'success': True,
                'meals': formatted_meals,
                'date': date
            })
        
        elif request.method == 'POST':
            # Log new meal
            data = request.get_json()
            
            meal_data = {
                'meal_type': data['meal_type'],
                'food_name': data['food_name'],
                'serving_size': data.get('serving_size', ''),
                'calories': data.get('calories', 0),
                'protein': data.get('protein', 0),
                'carbs': data.get('carbs', 0),
                'fats': data.get('fats', 0),
                'date': data.get('date', get_ist_time().date().isoformat())
            }
            
            db.log_meal(int(user_id), meal_data)
            
            # Update daily report
            db.update_daily_report(int(user_id), meal_data['date'])
            
            return jsonify({
                'success': True,
                'message': 'Meal logged successfully'
            })
            
    except Exception as e:
        return jsonify({'error': f'Diet log error: {str(e)}'}), 500

@app.route('/api/diet-log/<int:meal_id>', methods=['DELETE'])
def delete_meal(meal_id):
    """Delete a specific meal"""
    try:
        token = request.headers.get('Authorization')
        if not token or not token.startswith('Bearer '):
            return jsonify({'error': 'Authorization token required'}), 401
        
        token = token.replace('Bearer ', '')
        user_id = verify_token(token)
        
        if not user_id:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        # Delete the meal
        success = db.delete_meal(int(user_id), meal_id)
        
        if success:
            return jsonify({'success': True, 'message': 'Meal deleted successfully'})
        else:
            return jsonify({'error': 'Meal not found'}), 404
            
    except Exception as e:
        return jsonify({'error': f'Delete meal error: {str(e)}'}), 500

# Exercise routes
@app.route('/api/exercise', methods=['GET', 'POST'])
def exercise():
    """Handle exercise logging with task-based system"""
    try:
        token = request.headers.get('Authorization')
        if not token or not token.startswith('Bearer '):
            return jsonify({'error': 'Authorization token required'}), 401
        
        token = token.replace('Bearer ', '')
        user_id = verify_token(token)
        
        if not user_id:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        if request.method == 'GET':
            # Get exercise tasks for today
            today = get_ist_time().date().isoformat()
            
            # Generate exercise tasks for today if not exists
            exercise_tasks = db.generate_daily_exercise_tasks(int(user_id), today)
            exercise_summary = db.calculate_exercise_summary(int(user_id), today)
            
            return jsonify({
                'success': True,
                'exercise_tasks': exercise_tasks,
                'compliance_score': exercise_summary['compliance_score'],
                'total_tasks': exercise_summary['total_tasks'],
                'effective_minutes': exercise_summary['effective_minutes'],
                'effective_calories': exercise_summary['effective_calories']
            })
        
        elif request.method == 'POST':
            # Log exercise task completion
            data = request.get_json()
            task_id = data.get('task_id')
            completion_percent = data.get('completion_percent', 0)
            
            if not task_id:
                return jsonify({'error': 'task_id is required for exercise logging'}), 400
            
            today = get_ist_time().date().isoformat()
            
            # Update task completion
            db.update_exercise_task_completion(int(user_id), today, task_id, completion_percent)
            
            # Update daily report
            db.update_daily_report(int(user_id), today)
            
            # Get updated summary
            exercise_summary = db.calculate_exercise_summary(int(user_id), today)
            
            # Get current exercise tasks to return
            exercise_tasks = db.get_daily_exercise_tasks(int(user_id), today)
            
            return jsonify({
                'success': True,
                'message': 'Exercise task updated successfully',
                'exercise_tasks': exercise_tasks,
                'compliance_score': exercise_summary['compliance_score'],
                'total_tasks': exercise_summary['total_tasks'],
                'effective_minutes': exercise_summary['effective_minutes'],
                'effective_calories': exercise_summary['effective_calories']
            })
            
    except Exception as e:
        return jsonify({'error': f'Exercise error: {str(e)}'}), 500

# Water routes
@app.route('/api/water', methods=['GET', 'POST'])
def water():
    """Handle water logging with task-based system"""
    try:
        token = request.headers.get('Authorization')
        if not token or not token.startswith('Bearer '):
            return jsonify({'error': 'Authorization token required'}), 401
        
        token = token.replace('Bearer ', '')
        user_id = verify_token(token)
        
        if not user_id:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        if request.method == 'GET':
            # Get water tasks for today
            today = get_ist_time().date().isoformat()
            
            # Generate water tasks for today if not exists
            water_plan = db.generate_daily_water_tasks(int(user_id), today)
            water_tasks = db.get_daily_water_tasks(int(user_id), today)
            water_summary = db.calculate_water_summary(int(user_id), today)
            
            return jsonify({
                'success': True,
                'water_tasks': water_tasks,
                'water_plan': water_plan,
                'compliance_score': water_summary['compliance_score'],
                'total_tasks': water_summary['total_tasks'],
                'effective_ml': water_summary['effective_ml']
            })
        
        elif request.method == 'POST':
            # Log water task completion
            data = request.get_json()
            task_id = data.get('task_id')
            completion_percent = data.get('completion_percent', 0)
            
            if not task_id:
                return jsonify({'error': 'task_id is required for water logging'}), 400
            
            today = get_ist_time().date().isoformat()
            
            # Update task completion
            db.update_water_task_completion(int(user_id), today, task_id, completion_percent)
            
            # Update daily report
            db.update_daily_report(int(user_id), today)
            
            # Get updated summary and tasks
            water_summary = db.calculate_water_summary(int(user_id), today)
            water_tasks = db.get_daily_water_tasks(int(user_id), today)
            water_plan = db.generate_daily_water_tasks(int(user_id), today)
            
            return jsonify({
                'success': True,
                'message': 'Water task updated successfully',
                'water_tasks': water_tasks,
                'water_plan': water_plan,
                'compliance_score': water_summary['compliance_score'],
                'total_tasks': water_summary['total_tasks'],
                'effective_ml': water_summary['effective_ml']
            })
            
    except Exception as e:
        return jsonify({'error': f'Water error: {str(e)}'}), 500

# Admin routes
@app.route('/api/admin/users', methods=['GET'])
def get_all_users():
    """Get all users for admin dashboard"""
    try:
        # This should require admin authentication
        users = db.get_all_users()
        
        return jsonify({
            'success': True,
            'users': users,
            'total_count': len(users)
        })
        
    except Exception as e:
        return jsonify({'error': f'Admin users error: {str(e)}'}), 500

# Daily reports routes
@app.route('/api/reports/daily', methods=['GET'])
def get_daily_reports():
    """Get daily reports for authenticated user"""
    try:
        token = request.headers.get('Authorization')
        if not token or not token.startswith('Bearer '):
            return jsonify({'error': 'Authorization token required'}), 401
        
        token = token.replace('Bearer ', '')
        user_id = verify_token(token)
        
        if not user_id:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        # Get query parameters
        days = request.args.get('days', 7, type=int)
        
        # Get daily reports
        reports = db.get_daily_reports(int(user_id), days)
        
        return jsonify({
            'success': True,
            'reports': reports,
            'total_count': len(reports)
        })
        
    except Exception as e:
        return jsonify({'error': f'Daily reports error: {str(e)}'}), 500

@app.route('/api/reports/daily/<date>', methods=['GET'])
def get_daily_report_by_date(date):
    """Get daily report for a specific date"""
    try:
        token = request.headers.get('Authorization')
        if not token or not token.startswith('Bearer '):
            return jsonify({'error': 'Authorization token required'}), 401
        
        token = token.replace('Bearer ', '')
        user_id = verify_token(token)
        
        if not user_id:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        # Get daily report for specific date
        report = db.get_daily_report(int(user_id), date)
        
        if not report:
            # Generate report for today if not exists
            today = get_ist_time().date().isoformat()
            if date == today:
                db.update_daily_report(int(user_id), date)
                report = db.get_daily_report(int(user_id), date)
        
        return jsonify({
            'success': True,
            'report': report
        })
        
    except Exception as e:
        return jsonify({'error': f'Daily report error: {str(e)}'}), 500

@app.route('/api/reports/summary', methods=['GET'])
def get_reports_summary():
    """Get summary of user's reports"""
    try:
        token = request.headers.get('Authorization')
        if not token or not token.startswith('Bearer '):
            return jsonify({'error': 'Authorization token required'}), 401
        
        token = token.replace('Bearer ', '')
        user_id = verify_token(token)
        
        if not user_id:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        # Get range parameter
        range_param = request.args.get('range', 'week')
        
        if range_param == 'week':
            days = 7
        elif range_param == 'month':
            days = 30
        else:
            days = 7
        
        # Get daily reports
        reports = db.get_daily_reports(int(user_id), days)
        
        # Calculate summary statistics
        total_calories = sum(r['total_calories_consumed'] or 0 for r in reports)
        total_protein = sum(r['total_protein'] or 0 for r in reports)
        total_water = sum(r['total_water_ml'] or 0 for r in reports)
        total_exercise = sum(r['total_exercise_minutes'] or 0 for r in reports)
        total_calories_burned = sum(r['total_calories_burned'] or 0 for r in reports)
        
        summary = {
            'period': range_param,
            'days_analyzed': len(reports),
            'total_calories_consumed': total_calories,
            'avg_daily_calories': total_calories / len(reports) if reports else 0,
            'total_protein': total_protein,
            'avg_daily_protein': total_protein / len(reports) if reports else 0,
            'total_water_ml': total_water,
            'avg_daily_water': total_water / len(reports) if reports else 0,
            'total_exercise_minutes': total_exercise,
            'avg_daily_exercise': total_exercise / len(reports) if reports else 0,
            'total_calories_burned': total_calories_burned,
            'avg_daily_calories_burned': total_calories_burned / len(reports) if reports else 0,
            'net_calories': total_calories - total_calories_burned
        }
        
        return jsonify({
            'success': True,
            'summary': summary,
            'detailed_reports': reports
        })
        
    except Exception as e:
        return jsonify({'error': f'Reports summary error: {str(e)}'}), 500

# Health check
@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'message': 'Database-Enabled Diet API is running',
        'database': 'SQLite',
        'timestamp': get_ist_time().isoformat()
    })

# Root endpoint
@app.route('/')
def home():
    """Home page with API information"""
    return jsonify({
        'message': 'Diet Recommendation System API (Database-Enabled)',
        'version': '2.0.0',
        'status': 'running',
        'database': 'SQLite',
        'features': [
            'Persistent data storage',
            'User authentication',
            'Diet logging',
            'Exercise tracking',
            'Water monitoring',
            'Admin dashboard'
        ],
        'endpoints': {
            'auth': {
                'login': 'POST /api/auth/login',
                'register': 'POST /api/auth/register',
                'profile': 'GET /api/auth/profile'
            },
            'features': {
                'diet_log': 'GET/POST /api/diet-log',
                'exercise': 'GET/POST /api/exercise',
                'water': 'GET/POST /api/water'
            },
            'admin': {
                'users': 'GET /api/admin/users'
            }
        },
        'frontend_url': 'http://localhost:3000',
        'health_check': '/api/health'
    })

if __name__ == '__main__':
    print("Starting Database-Enabled Diet Recommendation System...")
    print("Database: SQLite")
    print("Backend will be available at: http://localhost:5000")
    print("Press Ctrl+C to stop the server")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
