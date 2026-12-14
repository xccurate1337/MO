export interface SHAPFactor {
  feature: string;
  name: string;
  impact: number;
  value: number;
  direction: 'increase_risk' | 'decrease_risk';
}

export interface ScoringResult {
  id?: number;
  application_id: string;
  borrower_name: string;
  default_probability: number;
  default_percentage: number;
  risk_category: 'Низкий' | 'Средний' | 'Высокий';
  risk_color: string;
  model_used: string;
  recommendation: string;
  thresholds: {
    low: number;
    high: number;
  };
  features_processed: Record<string, any>;
  shap_factors: SHAPFactor[];
}

export interface EvaluationItem {
  id: number;
  application_id: string;
  created_at: string;
  borrower_name: string;
  limit_bal: number;
  age: number;
  default_probability: number;
  default_percentage: number;
  risk_category: 'Низкий' | 'Средний' | 'Высокий';
  model_used: string;
  decision_notes?: string;
  shap_factors?: SHAPFactor[];
  input_data?: Record<string, any>;
}

export interface DashboardStats {
  total_count: number;
  low_risk_count: number;
  moderate_risk_count: number;
  high_risk_count: number;
  low_risk_percent: number;
  moderate_risk_percent: number;
  high_risk_percent: number;
  avg_probability: number;
  avg_percentage: number;
  risk_distribution: { name: string; value: number; color: string }[];
  probability_histogram: { range: string; count: number }[];
  dynamics: { date: string; total: number; avg_risk: number; high_risk: number }[];
  recent_evaluations: EvaluationItem[];
}

export interface ModelMetric {
  name: string;
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  roc_auc: number;
  train_time_sec: number;
  infer_time_ms_per_sample: number;
  is_best: boolean;
}

export interface ModelAnalytics {
  models: ModelMetric[];
  roc_curves: Record<string, { fpr: number; tpr: number }[]>;
  confusion_matrices: Record<string, {
    matrix: number[][];
    labels: string[];
    tn: number;
    fp: number;
    fn: number;
    tp: number;
  }>;
  dataset_info: {
    name: string;
    total_records: number;
    train_records: number;
    test_records: number;
    num_features: number;
    target_variable: string;
    class_distribution: {
      "0_non_default": number;
      "1_default": number;
      default_percentage: number;
    };
    features: string[];
  };
  global_shap: { feature: string; name: string; importance: number }[];
  primary_model: string;
  primary_reason: string;
}

export interface RAGDocument {
  id: number;
  filename: string;
  file_type: string;
  file_size: number;
  uploaded_at: string;
  total_chunks: number;
  status: string;
}

export interface SystemStatus {
  status: string;
  app_name: string;
  version: string;
  models_loaded: string[];
  evaluations_count: number;
  rag_documents_count: number;
  database?: {
    is_online: boolean;
    path?: string;
    error?: string | null;
  };
  ollama: {
    is_online: boolean;
    url: string;
    models: string[];
    active_model: string | null;
    message: string;
  };
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;
  model?: string;
  rag_sources?: string[];
}
