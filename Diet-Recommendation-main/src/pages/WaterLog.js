import React, { useState, useEffect, useCallback } from 'react';
import { Container, Card, Button, Row, Col, Alert, Badge, Form, ButtonGroup } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const ML_PER_GLASS = 250;
const PRESETS = [25, 50, 75, 100];

const WaterLog = () => {
  const { token, authFetch } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const [waterTasks, setWaterTasks] = useState([]);
  const [complianceScore, setComplianceScore] = useState(0);
  const [totalTasks, setTotalTasks] = useState(0);
  const [waterGoalMl, setWaterGoalMl] = useState(0);
  const [waterEffectiveMl, setWaterEffectiveMl] = useState(0);
  const [encouragement, setEncouragement] = useState('');
  const [rewardImage, setRewardImage] = useState('');
  const [pctChoice, setPctChoice] = useState({});

  const pctFor = (id) => (pctChoice[id] !== undefined ? pctChoice[id] : 100);
  const setPctFor = (id, v) => setPctChoice((p) => ({ ...p, [id]: Number(v) }));

  const loadToday = useCallback(async () => {
    console.log('loadToday called');
    
    const res = await authFetch('/api/water');
    if (res.status === 401) {
      navigate('/login');
      return;
    }
    const data = await res.json();
    console.log('Water API Response:', data);
    if (!res.ok) {
      setError(data.error || 'Failed to load water tasks');
      return;
    }
    
    // Force immediate state update
    const newComplianceScore = Number(data.compliance_score) || 0;
    const newTotalTasks = Number(data.total_tasks) || 0;
    const newWaterGoalMl = Number(data.water_goal_ml) || 0;
    const newWaterEffectiveMl = Number(data.water_effective_ml) || 0;
    
    console.log('Setting new state:', {
      complianceScore: newComplianceScore,
      totalTasks: newTotalTasks,
      waterGoalMl: newWaterGoalMl,
      waterEffectiveMl: newWaterEffectiveMl
    });
    
    setWaterTasks(data.water_tasks || []);
    setComplianceScore(newComplianceScore);
    setTotalTasks(newTotalTasks);
    setWaterGoalMl(newWaterGoalMl);
    setWaterEffectiveMl(newWaterEffectiveMl);
    
    console.log('State updated successfully');
  }, [authFetch, navigate]);

  useEffect(() => {
    if (!token) {
      navigate('/login');
      return;
    }
    loadToday();
  }, [token, navigate]); // Removed loadToday from dependencies

  const handleLog = async (taskId) => {
    setError('');
    setLoading(true);
    setEncouragement('');
    setRewardImage('');
    
    console.log('Before POST - Current state:', {
      complianceScore,
      totalTasks,
      waterGoalMl,
      waterEffectiveMl
    });

    try {
      const res = await authFetch('/api/water', {
        method: 'POST',
        body: { task_id: taskId, completion_percent: pctFor(taskId) },
      });
      const data = await res.json();
      console.log('Water API Response:', data);
      if (!res.ok) {
        setError(data.error || 'Could not save water progress');
        return;
      }

      setEncouragement(data.encouragement || 'Progress saved!');
      setRewardImage(data.reward_image || '');
      console.log('Before loadToday - API response data:', {
        complianceScore: data.compliance_score,
        totalTasks: data.total_tasks,
        waterGoalMl: data.water_goal_ml,
        waterEffectiveMl: data.water_effective_ml
      });
      await loadToday();
      console.log('After loadToday - State should be updated');
    } catch {
      setError('Network error');
    } finally {
      setLoading(false);
    }
  };

  const fullCount = waterTasks.filter((t) => (t.completion_percent ?? 0) >= 100).length;

  return (
    <Container className="py-4">
      <h2 className="mb-2">Water — log how much you drank</h2>
      <p className="text-muted mb-4">
        Times and glass targets come from your plan. For each slot, record roughly what fraction you drank (50%, 70%,
        etc.). Reports and totals use these percentages.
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
            <Col md={4}>
              <h4>{complianceScore}%</h4>
              <p className="text-muted small mb-0">Avg completion (all slots)</p>
            </Col>
            <Col md={4}>
              <h4>
                {fullCount}/{totalTasks || '—'}
              </h4>
              <p className="text-muted small mb-0">Slots at 100%</p>
            </Col>
            <Col md={4}>
              <h4>
                {waterEffectiveMl.toLocaleString()} / {waterGoalMl.toLocaleString()} ml
              </h4>
              <p className="text-muted small mb-0">
                Effective (~{(waterEffectiveMl / ML_PER_GLASS).toFixed(1)} / {(waterGoalMl / ML_PER_GLASS).toFixed(1)}{' '}
                glasses)
              </p>
            </Col>
          </Row>
        </Card.Body>
      </Card>

      <Row>
        <Col md={12}>
          <Card>
            <Card.Body>
              <Card.Title>Today&apos;s water schedule</Card.Title>
              {waterTasks.length === 0 ? (
                <Alert variant="info">No water tasks yet. Complete your diet plan first.</Alert>
              ) : (
                <div className="task-list">
                  {waterTasks.map((task) => {
                    const logged = task.completion_percent != null ? Number(task.completion_percent) : 0;
                    return (
                      <div key={task.id} className="border rounded p-3 mb-3">
                        <div className="d-flex flex-wrap align-items-start justify-content-between gap-3">
                          <div className="d-flex align-items-start">
                            <span className="me-3" style={{ fontSize: '1.5rem' }}>
                              {task.icon}
                            </span>
                            <div>
                              <h6 className="mb-1">{task.time}</h6>
                              <p className="mb-1 text-muted small">
                                Target: {task.glasses} glasses — {task.purpose}
                              </p>
                              {logged > 0 && (
                                <Badge bg={logged >= 100 ? 'success' : 'info'} className="me-2">
                                  Logged: {logged}%
                                </Badge>
                              )}
                              {task.completed_at && (
                                <small className="text-muted d-block">
                                  Updated{' '}
                                  {new Date(task.completed_at).toLocaleTimeString('en-US', {
                                    hour: '2-digit',
                                    minute: '2-digit',
                                    hour12: true,
                                  })}
                                </small>
                              )}
                            </div>
                          </div>
                          <div className="d-flex flex-column align-items-stretch gap-2" style={{ minWidth: '220px' }}>
                            <Form.Label className="small mb-0 text-muted">How much of this slot?</Form.Label>
                            <ButtonGroup size="sm" className="flex-wrap">
                              {PRESETS.map((p) => (
                                <Button
                                  key={p}
                                  variant={pctFor(task.id) === p ? 'primary' : 'outline-primary'}
                                  onClick={() => setPctFor(task.id, p)}
                                  disabled={loading}
                                >
                                  {p}%
                                </Button>
                              ))}
                            </ButtonGroup>
                            <Button variant="success" size="sm" onClick={() => handleLog(task.id)} disabled={loading}>
                              {loading ? 'Saving…' : 'Save progress'}
                            </Button>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Container>
  );
};

export default WaterLog;
