import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';

const AuthContext = createContext(null);

const TOKEN_KEY = 'diet_auth_token';

export function AuthProvider({ children }) {
  const [token, setTokenState] = useState(() => localStorage.getItem(TOKEN_KEY));
  const [user, setUser] = useState(null);
  const [recentExercise, setRecentExercise] = useState([]);
  const [waterToday, setWaterToday] = useState({ ml: 0, goal_ml: 2000 });
  const [todayMeals, setTodayMeals] = useState([]);

  useEffect(() => {
    if (token) {
      localStorage.setItem(TOKEN_KEY, token);
      // Restore user data from localStorage if available
      const storedUserData = localStorage.getItem('diet_user_data');
      if (storedUserData) {
        try {
          const userData = JSON.parse(storedUserData);
          setUser(userData);
        } catch (error) {
          console.error('Failed to restore user data:', error);
          localStorage.removeItem('diet_user_data');
        }
      }
      
      // Restore additional data
      const storedExerciseData = localStorage.getItem('diet_recent_exercise');
      if (storedExerciseData) {
        try {
          setRecentExercise(JSON.parse(storedExerciseData));
        } catch (error) {
          console.error('Failed to restore exercise data:', error);
        }
      }
      
      const storedWaterData = localStorage.getItem('diet_water_today');
      if (storedWaterData) {
        try {
          setWaterToday(JSON.parse(storedWaterData));
        } catch (error) {
          console.error('Failed to restore water data:', error);
        }
      }
      
      const storedMealsData = localStorage.getItem('diet_today_meals');
      if (storedMealsData) {
        try {
          setTodayMeals(JSON.parse(storedMealsData));
        } catch (error) {
          console.error('Failed to restore meals data:', error);
        }
      }
    } else {
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem('diet_user_data');
      localStorage.removeItem('diet_recent_exercise');
      localStorage.removeItem('diet_water_today');
      localStorage.removeItem('diet_today_meals');
      setUser(null);
      setRecentExercise([]);
      setWaterToday({ ml: 0, goal_ml: 2000 });
      setTodayMeals([]);
    }
  }, [token]);

  async function parseApiResponse(res) {
    const text = await res.text();
    if (!text) {
      return {};
    }
    try {
      return JSON.parse(text);
    } catch {
      const preview = text.replace(/\s+/g, ' ').slice(0, 180);
      throw new Error(
        res.ok
          ? 'Invalid response from server'
          : `Server returned non-JSON (${res.status}): ${preview || 'empty body'}`
      );
    }
  }

  const login = async (email, password) => {
    let res;
    try {
      res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });
    } catch (e) {
      throw new Error(
        e.message === 'Failed to fetch'
          ? 'Cannot reach the API. Start the Flask backend (port 5000) and use npm start with proxy.'
          : e.message
      );
    }
    const data = await parseApiResponse(res);
    if (!res.ok) {
      throw new Error(data.error || `Login failed (${res.status})`);
    }
    if (!data.token) {
      throw new Error('Login response missing token');
    }
    setTokenState(data.token);
    setUser(data.user);
    
    // Store complete user data in localStorage for persistence
    localStorage.setItem('diet_user_data', JSON.stringify(data.user));
    
    // Store additional user data
    if (data.recent_exercise) {
      setRecentExercise(data.recent_exercise);
      localStorage.setItem('diet_recent_exercise', JSON.stringify(data.recent_exercise));
    }
    
    if (data.water_today_ml !== undefined) {
      const waterData = { ml: data.water_today_ml, goal_ml: data.water_goal_ml || 2000 };
      setWaterToday(waterData);
      localStorage.setItem('diet_water_today', JSON.stringify(waterData));
    }
    
    if (data.meals) {
      setTodayMeals(data.meals);
      localStorage.setItem('diet_today_meals', JSON.stringify(data.meals));
    }
    
    return data;
  };

  const register = async (payload) => {
    let res;
    try {
      // Combine first and last name
      const name = `${payload.firstName} ${payload.lastName}`;
      
      // Prepare registration payload for backend
      const registrationData = {
        name: name,
        email: payload.email,
        password: payload.password,
        age: payload.age,
        gender: payload.gender,
        phone: payload.phone,
        // Don't set default weight/height - user will fill in diet plan
        activity_level: 'moderate', // Default, will be updated in diet form
        goal: 'maintenance', // Default, will be updated in diet form
      };

      res = await fetch('/api/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(registrationData),
      });
    } catch (e) {
      throw new Error(
        e.message === 'Failed to fetch'
          ? 'Cannot reach the API. Start the Flask backend (port 5000) and use npm start with proxy.'
          : e.message
      );
    }
    const data = await parseApiResponse(res);
    if (!res.ok) {
      throw new Error(data.error || `Registration failed (${res.status})`);
    }
    if (!data.token) {
      throw new Error('Registration response missing token');
    }
    setTokenState(data.token);
    setUser(data.user);
    
    // Store complete user data in localStorage for persistence
    localStorage.setItem('diet_user_data', JSON.stringify(data.user));
    
    return data;
  };

  const logout = useCallback(() => {
    setTokenState(null);
    setUser(null);
    setRecentExercise([]);
    setWaterToday({ ml: 0, goal_ml: 2000 });
    setTodayMeals([]);
    // Clear all stored data
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem('diet_user_data');
    localStorage.removeItem('diet_recent_exercise');
    localStorage.removeItem('diet_water_today');
    localStorage.removeItem('diet_today_meals');
  }, []);

  const authFetch = useCallback(
    async (path, options = {}) => {
      const headers = {
        ...(options.headers || {}),
      };
      if (token) {
        headers.Authorization = `Bearer ${token}`;
      }
      if (options.body && typeof options.body === 'object' && !(options.body instanceof FormData)) {
        headers['Content-Type'] = 'application/json';
      }
      const body =
        options.body && typeof options.body === 'object' && !(options.body instanceof FormData)
          ? JSON.stringify(options.body)
          : options.body;
      const res = await fetch(path, { ...options, headers, body });
      return res;
    },
    [token]
  );

  const value = {
    token,
    user,
    recentExercise,
    waterToday,
    todayMeals,
    isAuthenticated: !!token,
    login,
    register,
    logout,
    authFetch,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return ctx;
}
