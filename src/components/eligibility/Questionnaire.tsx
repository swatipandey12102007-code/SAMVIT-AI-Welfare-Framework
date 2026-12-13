import React, { useState } from 'react';
import { UserAnswers, QuestionnaireProps } from '../../types/eligibility';

const DEFAULT_ANSWERS: UserAnswers = {
  age: 28,
  gender: 'Female',
  category: 'OBC',
  state: 'Maharashtra',
  district: 'Pune',
  annualIncome: 240000,
  occupation: 'Micro Entrepreneur',
  loanAmount: 200000,
  loanPurpose: 'Artisan Business Expansion',
  isArtisan: false,
  hasCasteCertificate: true,
};

export const Questionnaire: React.FC<QuestionnaireProps> = ({
  initialValues,
  onSubmit,
  onCancel,
}) => {
  const [step, setStep] = useState<number>(1);
  const [formData, setFormData] = useState<UserAnswers>({
    ...DEFAULT_ANSWERS,
    ...initialValues,
  });

  const isEditing = Boolean(initialValues && Object.keys(initialValues).length > 0);

  const handleChange = (field: keyof UserAnswers, value: any) => {
    setFormData((prev) => ({
      ...prev,
      [field]: value,
    }));
  };

  const handleNext = (e: React.FormEvent) => {
    e.preventDefault();
    if (step < 3) {
      setStep((prev) => prev + 1);
    } else {
      onSubmit(formData);
    }
  };

  const handleBack = () => {
    if (step > 1) {
      setStep((prev) => prev - 1);
    }
  };

  return (
    <div className="card border-0 shadow-lg rounded-4 overflow-hidden bg-white max-w-3xl mx-auto my-4">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-blue-900 to-indigo-800 text-white p-6">
        <div className="flex justify-between items-center">
          <div>
            <span className="inline-block bg-amber-400 text-slate-900 text-xs font-bold px-3 py-1 rounded-full uppercase tracking-wider mb-2">
              {isEditing ? 'Editing Mode' : '2-Minute Smart Match'}
            </span>
            <h2 className="text-2xl font-bold font-outfit">
              {isEditing ? 'Update Your Assessment Data' : 'Find Eligible Government Schemes'}
            </h2>
          </div>
          {onCancel && (
            <button
              type="button"
              onClick={onCancel}
              className="bg-white/10 hover:bg-white/20 text-white px-4 py-2 rounded-lg text-sm font-semibold transition-all border border-white/20"
            >
              Cancel Edit
            </button>
          )}
        </div>

        {/* Step Progress Indicators */}
        <div className="flex items-center justify-between mt-6 pt-4 border-t border-white/10">
          {[
            { num: 1, title: 'Demographics' },
            { num: 2, title: 'Financial Profile' },
            { num: 3, title: 'Loan Intent' },
          ].map((s) => (
            <div key={s.num} className="flex items-center gap-2">
              <div
                className={`w-8 h-8 rounded-full flex items-center justify-center font-bold text-sm ${
                  step === s.num
                    ? 'bg-amber-400 text-slate-900 ring-4 ring-amber-400/30'
                    : step > s.num
                    ? 'bg-emerald-500 text-white'
                    : 'bg-white/20 text-white'
                }`}
              >
                {step > s.num ? '✓' : s.num}
              </div>
              <span className={`text-xs font-semibold hidden md:inline ${step === s.num ? 'text-white' : 'text-white/60'}`}>
                {s.title}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Form Body */}
      <form onSubmit={handleNext} className="p-6 md:p-8 space-y-6">
        {/* STEP 1: DEMOGRAPHICS */}
        {step === 1 && (
          <div className="space-y-6 animate-fade-in">
            <h3 className="text-lg font-bold text-slate-800 border-b pb-2 flex items-center gap-2">
              <span>👤</span> Step 1: Personal & Social Background
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label className="block text-sm font-semibold text-slate-700 mb-2">Age (Years)</label>
                <input
                  type="number"
                  min="18"
                  max="75"
                  required
                  value={formData.age}
                  onChange={(e) => handleChange('age', e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800"
                />
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-700 mb-2">Gender</label>
                <select
                  value={formData.gender}
                  onChange={(e) => handleChange('gender', e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800"
                >
                  <option value="Female">Female</option>
                  <option value="Male">Male</option>
                  <option value="Transgender">Transgender</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-700 mb-2">Social Category</label>
                <select
                  value={formData.category}
                  onChange={(e) => handleChange('category', e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800"
                >
                  <option value="OBC">OBC (Other Backward Class)</option>
                  <option value="SC">SC (Scheduled Caste)</option>
                  <option value="ST">ST (Scheduled Tribe)</option>
                  <option value="General">General Category</option>
                  <option value="Minority">Religious Minority</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-700 mb-2">State of Residence</label>
                <input
                  type="text"
                  required
                  value={formData.state}
                  onChange={(e) => handleChange('state', e.target.value)}
                  placeholder="e.g. Maharashtra, Uttar Pradesh"
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800"
                />
              </div>
            </div>
          </div>
        )}

        {/* STEP 2: FINANCIAL & OCCUPATION */}
        {step === 2 && (
          <div className="space-y-6 animate-fade-in">
            <h3 className="text-lg font-bold text-slate-800 border-b pb-2 flex items-center gap-2">
              <span>💼</span> Step 2: Financial & Employment Profile
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label className="block text-sm font-semibold text-slate-700 mb-2">Annual Family Income (₹)</label>
                <input
                  type="number"
                  min="0"
                  step="10000"
                  required
                  value={formData.annualIncome}
                  onChange={(e) => handleChange('annualIncome', e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800"
                />
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-700 mb-2">Primary Occupation / Activity</label>
                <select
                  value={formData.occupation}
                  onChange={(e) => handleChange('occupation', e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800"
                >
                  <option value="Micro Entrepreneur">Micro Entrepreneur / Small Business</option>
                  <option value="Artisan / Craftsman">Artisan / Traditional Craftsman</option>
                  <option value="Self Employed">Self-Employed Professional</option>
                  <option value="Street Vendor">Street Vendor / Trader</option>
                  <option value="Agriculture & Allied">Agriculture & Farmer</option>
                </select>
              </div>
            </div>

            <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-3">
              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={formData.isArtisan}
                  onChange={(e) => handleChange('isArtisan', e.target.checked)}
                  className="w-5 h-5 text-indigo-600 rounded border-slate-300 focus:ring-indigo-500"
                />
                <span className="text-sm font-medium text-slate-700">
                  I practice a traditional artisan or craft trade with hands & tools (e.g., weaver, potter, blacksmith, carpenter).
                </span>
              </label>

              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={formData.hasCasteCertificate}
                  onChange={(e) => handleChange('hasCasteCertificate', e.target.checked)}
                  className="w-5 h-5 text-indigo-600 rounded border-slate-300 focus:ring-indigo-500"
                />
                <span className="text-sm font-medium text-slate-700">
                  I possess an official Category / Caste certificate issued by competent authority.
                </span>
              </label>
            </div>
          </div>
        )}

        {/* STEP 3: LOAN INTENT */}
        {step === 3 && (
          <div className="space-y-6 animate-fade-in">
            <h3 className="text-lg font-bold text-slate-800 border-b pb-2 flex items-center gap-2">
              <span>🎯</span> Step 3: Loan Requirement & Purpose
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label className="block text-sm font-semibold text-slate-700 mb-2">Required Loan Amount (₹)</label>
                <input
                  type="number"
                  min="10000"
                  step="5000"
                  required
                  value={formData.loanAmount}
                  onChange={(e) => handleChange('loanAmount', e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800"
                />
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-700 mb-2">Loan Purpose</label>
                <select
                  value={formData.loanPurpose}
                  onChange={(e) => handleChange('loanPurpose', e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 text-slate-800"
                >
                  <option value="Artisan Business Expansion">Business / Shop Expansion</option>
                  <option value="Machinery & Tool Purchase">Machinery & Tool Purchase</option>
                  <option value="Working Capital">Working Capital & Raw Materials</option>
                  <option value="New Venture Setup">New Small Business Venture</option>
                  <option value="Green Mobility / EV Purchase">Green Mobility / EV Sanitation</option>
                </select>
              </div>
            </div>

            <div className="p-4 bg-emerald-50 rounded-xl border border-emerald-200 text-emerald-800 text-xs leading-relaxed flex items-center gap-3">
              <span className="text-xl">⚡</span>
              <span>
                <strong>Instant Scoring:</strong> Submitting will evaluate your answers against 30+ central & state welfare loan schemes, instant match percentages, and required document checklists.
              </span>
            </div>
          </div>
        )}

        {/* Footer Navigation Buttons */}
        <div className="flex items-center justify-between pt-6 border-t border-slate-200">
          <div>
            {step > 1 && (
              <button
                type="button"
                onClick={handleBack}
                className="px-5 py-2.5 rounded-xl border border-slate-300 text-slate-700 font-semibold text-sm hover:bg-slate-50 transition-all"
              >
                ← Back
              </button>
            )}
            {onCancel && step === 1 && (
              <button
                type="button"
                onClick={onCancel}
                className="px-5 py-2.5 rounded-xl border border-slate-300 text-slate-700 font-semibold text-sm hover:bg-slate-50 transition-all"
              >
                Cancel & Return to Matches
              </button>
            )}
          </div>

          <button
            type="submit"
            className="px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-sm shadow-lg shadow-indigo-600/30 transition-all flex items-center gap-2"
          >
            {step === 3 ? (isEditing ? 'Save & Update Matches ✨' : 'Find My Matches ✨') : 'Continue →'}
          </button>
        </div>
      </form>
    </div>
  );
};
