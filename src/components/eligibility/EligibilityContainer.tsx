import React, { useState } from 'react';
import { useEligibilityStorage } from '../../hooks/useEligibilityStorage';
import { matchSchemes } from '../../utils/schemeMatcher';
import { Questionnaire } from './Questionnaire';
import { ResultsView } from './ResultsView';
import { UserAnswers } from '../../types/eligibility';

/**
 * Top-Level Container for Client-Side Scheme Eligibility Matching Tool.
 * Manages view switching between Questionnaire & Results, persistence via useEligibilityStorage,
 * pre-fill during edit mode, and safe cancellation.
 */
export const EligibilityContainer: React.FC = () => {
  const { eligibilityData, saveEligibility, clearEligibility, error } = useEligibilityStorage();
  const [isEditing, setIsEditing] = useState<boolean>(false);

  // Form submission handler: Runs matching engine and persists results
  const handleSubmitQuestionnaire = (answers: UserAnswers) => {
    const matches = matchSchemes(answers);
    saveEligibility(answers, matches);
    setIsEditing(false);
  };

  // Trigger editing mode: Pre-fills questionnaire with saved userAnswers
  const handleStartEdit = () => {
    setIsEditing(true);
  };

  // Cancel editing mode: Returns to ResultsView without losing matches
  const handleCancelEdit = () => {
    setIsEditing(false);
  };

  // Clear data handler: Wipes localStorage and resets to initial questionnaire view
  const handleClearData = () => {
    clearEligibility();
    setIsEditing(false);
  };

  // If error occurred during storage ops
  if (error) {
    console.warn('EligibilityContainer storage warning:', error);
  }

  // Determine active view
  const isCompleted = eligibilityData?.isCompleted ?? false;

  return (
    <div className="min-h-screen bg-slate-50 py-8 px-4 font-sans text-slate-800">
      <div className="max-w-6xl mx-auto">
        {/* Storage Error Warning Alert if any */}
        {error && (
          <div className="mb-4 p-4 bg-amber-50 border border-amber-200 rounded-xl text-amber-800 text-xs font-semibold flex items-center gap-2">
            <span>⚠️</span>
            <span>{error} (Your assessment session will run in temporary browser memory).</span>
          </div>
        )}

        {/* VIEW 1: QUESTIONNAIRE (If not completed OR in editing mode) */}
        {(!isCompleted || isEditing) && (
          <Questionnaire
            initialValues={isCompleted ? eligibilityData?.userAnswers : undefined}
            onSubmit={handleSubmitQuestionnaire}
            onCancel={isCompleted ? handleCancelEdit : undefined}
          />
        )}

        {/* VIEW 2: RESULTS VIEW (If completed AND not currently editing) */}
        {isCompleted && !isEditing && eligibilityData && (
          <ResultsView
            data={eligibilityData}
            onEdit={handleStartEdit}
            onClear={handleClearData}
          />
        )}
      </div>
    </div>
  );
};
