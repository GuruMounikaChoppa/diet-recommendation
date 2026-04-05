import React, { useState, useEffect, useCallback } from 'react';
import { Container, Card, Button, Row, Col, Alert, Badge, Form, ButtonGroup } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const PRESETS = [25, 50, 75, 100];

const ExerciseLog = () => {
  const { token, authFetch } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const [exerciseTasks, setExerciseTasks] = useState([]);
  const [complianceScore, setComplianceScore] = useState(0);
  const [totalTasks, setTotalTasks] = useState(0);
  const [effectiveMinutes, setEffectiveMinutes] = useState(0);
  const [effectiveCalories, setEffectiveCalories] = useState(0);
  const [encouragement, setEncouragement] = useState('');
  const [rewardImage, setRewardImage] = useState('');
  const [pctChoice, setPctChoice] = useState({});
  const [updateKey, setUpdateKey] = useState(0); // Force re-render after updates

  const pctFor = (id) => (pctChoice[id] !== undefined ? pctChoice[id] : 100);
  const setPctFor = (id, v) => setPctChoice((p) => ({ ...p, [id]: Number(v) }));

  const loadToday = useCallback(async () => {
    console.log('loadToday called');
    
    const res = await authFetch('/api/exercise');
    if (res.status === 401) {
      navigate('/login');
      return;
    }
    const data = await res.json();
    console.log('Exercise API Response:', data);
    if (!res.ok) {
      setError(data.error || 'Failed to load exercise tasks');
      return;
    }
    
    // Force immediate state update
    const newComplianceScore = Number(data.compliance_score) || 0;
    const newTotalTasks = Number(data.total_tasks) || 0;
    const newEffectiveMinutes = Number(data.effective_minutes) || 0;
    const newEffectiveCalories = Number(data.effective_calories) || 0;
    
    console.log('Setting new state:', {
      complianceScore: newComplianceScore,
      totalTasks: newTotalTasks,
      effectiveMinutes: newEffectiveMinutes,
      effectiveCalories: newEffectiveCalories
    });
    
    setExerciseTasks(data.exercise_tasks || []);
    setComplianceScore(newComplianceScore);
    setTotalTasks(newTotalTasks);
    setEffectiveMinutes(newEffectiveMinutes);
    setEffectiveCalories(newEffectiveCalories);
    
    console.log('State updated successfully');
  }, [authFetch, navigate]);

  useEffect(() => {
    if (!token) {
      navigate('/login');
      return;
    }
    loadToday();
  }, [token, navigate, loadToday, updateKey]);

  const handleLog = async (taskId) => {
    setError('');
    setLoading(true);
    setEncouragement('');
    setRewardImage('');
    
    console.log('Before POST - Current state:', {
      complianceScore,
      totalTasks,
      effectiveMinutes,
      effectiveCalories
    });

    try {
      const res = await authFetch('/api/exercise', {
        method: 'POST',
        body: { task_id: taskId, completion_percent: pctFor(taskId) },
      });
      const data = await res.json();
      console.log('Exercise API Response:', data);
      if (!res.ok) {
        setError(data.error || 'Could not save exercise progress');
        return;
      }

      setEncouragement(data.encouragement || 'Progress saved!');
      setRewardImage(data.reward_image || '');
      
      // Update state directly from API response instead of reloading
      const newComplianceScore = Number(data.compliance_score) || 0;
      const newTotalTasks = Number(data.total_tasks) || 0;
      const newEffectiveMinutes = Number(data.effective_minutes) || 0;
      const newEffectiveCalories = Number(data.effective_calories) || 0;
      
      console.log('Exercise POST - Updating state with:', {
        complianceScore: newComplianceScore,
        totalTasks: newTotalTasks,
        effectiveMinutes: newEffectiveMinutes,
        effectiveCalories: newEffectiveCalories
      });
      
      setComplianceScore(newComplianceScore);
      setTotalTasks(newTotalTasks);
      setEffectiveMinutes(newEffectiveMinutes);
      setEffectiveCalories(newEffectiveCalories);
      setUpdateKey(prev => prev + 1); // Force re-render
      
      // Force immediate re-render with flushSync
      setTimeout(() => {
        console.log('Exercise Display - State after timeout:', {
          complianceScore: newComplianceScore,
          totalTasks: newTotalTasks,
          effectiveMinutes: newEffectiveMinutes,
          effectiveCalories: newEffectiveCalories
        });
      }, 0); // Immediate flush
      
      console.log('State updated from API response:', {
        complianceScore: newComplianceScore,
        totalTasks: newTotalTasks,
        effectiveMinutes: newEffectiveMinutes,
        effectiveCalories: newEffectiveCalories
      });
    } catch {
      setError('Network error');
    } finally {
      setLoading(false);
    }
  };

  const fullCount = exerciseTasks.filter((t) => (t.completion_percent ?? 0) >= 100).length;
  const values = exerciseTasks.map((t) => t.completion_percent ?? 0);

  console.log('Exercise Display - Current state values:', {
    complianceScore,
    totalTasks,
    effectiveMinutes,
    effectiveCalories,
    fullCount,
    values
  });

  // Debug state updates
  useEffect(() => {
    console.log('Exercise useEffect - State changed:', {
      complianceScore,
      totalTasks,
      effectiveMinutes,
      effectiveCalories,
      fullCount,
      exerciseTasksLength: exerciseTasks.length
    });
  }, [complianceScore, totalTasks, effectiveMinutes, effectiveCalories, fullCount, exerciseTasks]);

  return (
    <Container className="py-4">
      <h2 className="mb-2">Exercise — log how much you did</h2>
      <p className="text-muted mb-4">
        Your workouts are preset from your diet plan. Choose roughly what percent you completed (e.g. 50%, 70%) for each
        activity. Reports and your score use these values.
      </p>

      {error && <Alert variant="danger">{error}</Alert>}
      {encouragement && (
        <Alert variant="success" className="mb-4">
          <div className="d-flex align-items-center">
            <div className="flex-grow-1">
              <h5 className="mb-2">{encouragement}</h5>
              {rewardImage && (
                <img src={rewardImage} alt="Reward" className="img-fluid rounded" style={{ maxWidth: '200px' }} />
              )}
            </div>
          </div>
        </Alert>
      )}
      
      <Card className="mb-4">
        <Card.Body>
          <Card.Title>Today&apos;s summary</Card.Title>
          <Row className="text-center">
            <Col md={3}>
              <h4>{complianceScore}%</h4>
              <p className="text-muted small mb-0">Avg completion (all tasks)</p>
            </Col>
            <Col md={6}>
                <h4>
                  {fullCount}/{totalTasks || '—'}
                </h4>
                <p className="text-muted small mb-0">At 100%</p>
              </Col>
            <Col md={3}>
              <h4>{effectiveMinutes}</h4>
              <p className="text-muted small mb-0">Effective minutes</p>
            </Col>
            <Col md={3}>
              <h4>{effectiveCalories}</h4>
              <p className="text-muted small mb-0">Est. kcal (from % × duration)</p>
            </Col>
          </Row>
        </Card.Body>
      </Card>
      )}
    </Container>
  );
};

export default ExerciseLog;
