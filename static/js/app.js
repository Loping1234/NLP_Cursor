// Global variables
let currentQuiz = null;

// Initialize when DOM is ready
$(document).ready(function() {
    // Handle form submission
    $('#uploadForm').on('submit', function(e) {
        e.preventDefault();
        uploadAndGenerateQuiz();
    });
});

// Upload file and generate quiz
async function uploadAndGenerateQuiz() {
    const formData = new FormData();
    const fileInput = $('#fileInput')[0];
    
    if (!fileInput.files[0]) {
        showError('Please select a file to upload.');
        return;
    }
    
    // Validate file size (16MB max)
    if (fileInput.files[0].size > 16 * 1024 * 1024) {
        showError('File size exceeds 16MB limit.');
        return;
    }
    
    // Get selected question types
    const questionTypes = [];
    $('input[name="question_types"]:checked').each(function() {
        questionTypes.push($(this).val());
    });
    
    if (questionTypes.length === 0) {
        showError('Please select at least one question type.');
        return;
    }
    
    // Prepare form data
    formData.append('file', fileInput.files[0]);
    formData.append('num_questions', $('#numQuestions').val());
    formData.append('difficulty', $('#difficulty').val());
    formData.append('question_types', JSON.stringify(questionTypes));
    
    // Show progress
    showProgress(0, 'Uploading file...');
    
    try {
        const response = await fetch('/api/generate-quiz', {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Failed to generate quiz');
        }
        
        const data = await response.json();
        
        // Update progress
        updateProgress(50, 'Analyzing document...');
        
        // Display analysis results
        displayAnalysis(data.analysis);
        
        // Update progress
        updateProgress(100, 'Quiz generated successfully!');
        
        // Display quiz
        currentQuiz = data.quiz;
        displayQuiz(data.quiz);
        
        // Hide progress after a delay
        setTimeout(() => {
            $('#progressSection').fadeOut();
        }, 1000);
        
    } catch (error) {
        showError(error.message);
        $('#progressSection').hide();
    }
}

// Show progress section
function showProgress(percentage, text) {
    $('#progressSection').show();
    $('#progressBar').css('width', percentage + '%');
    $('#progressText').text(text);
}

// Update progress
function updateProgress(percentage, text) {
    $('#progressBar').animate({ width: percentage + '%' }, 500);
    $('#progressText').text(text);
}

// Display document analysis
function displayAnalysis(analysis) {
    const analysisContent = $('#analysisContent');
    analysisContent.empty();
    
    // Create statistics cards
    const stats = [
        {
            icon: 'fa-file-alt',
            value: analysis.statistics.total_pages,
            label: 'Total Pages'
        },
        {
            icon: 'fa-font',
            value: analysis.statistics.total_words.toLocaleString(),
            label: 'Total Words'
        },
        {
            icon: 'fa-paragraph',
            value: analysis.statistics.total_paragraphs,
            label: 'Paragraphs'
        },
        {
            icon: 'fa-tachometer-alt',
            value: analysis.readability.difficulty_level.replace('_', ' ').toUpperCase(),
            label: 'Difficulty'
        }
    ];
    
    stats.forEach(stat => {
        const statCard = `
            <div class="col-md-3 mb-3">
                <div class="stat-card">
                    <div class="stat-icon text-primary">
                        <i class="fas ${stat.icon}"></i>
                    </div>
                    <div class="stat-value">${stat.value}</div>
                    <div class="stat-label">${stat.label}</div>
                </div>
            </div>
        `;
        analysisContent.append(statCard);
    });
    
    // Add key concepts
    if (analysis.key_concepts && analysis.key_concepts.length > 0) {
        const conceptsHtml = `
            <div class="col-12 mt-3">
                <h5>Key Concepts</h5>
                <div class="d-flex flex-wrap gap-2">
                    ${analysis.key_concepts.slice(0, 10).map(concept => 
                        `<span class="badge bg-primary">${concept.concept}</span>`
                    ).join('')}
                </div>
            </div>
        `;
        analysisContent.append(conceptsHtml);
    }
    
    $('#analysisSection').fadeIn();
}

// Display quiz
function displayQuiz(quiz) {
    const quizContent = $('#quizContent');
    quizContent.empty();
    
    // Add quiz title and metadata
    const quizHeader = `
        <div class="mb-4">
            <h3>${quiz.title}</h3>
            <p class="text-muted">
                ${quiz.total_questions} questions • 
                Difficulty: ${quiz.difficulty.charAt(0).toUpperCase() + quiz.difficulty.slice(1)}
            </p>
        </div>
    `;
    quizContent.append(quizHeader);
    
    // Add questions
    quiz.questions.forEach((question, index) => {
        const questionHtml = createQuestionHtml(question, index + 1);
        quizContent.append(questionHtml);
    });
    
    $('#quizSection').fadeIn();
}

// Create HTML for a single question
function createQuestionHtml(question, number) {
    let questionHtml = `
        <div class="quiz-question fade-in">
            <div class="d-flex align-items-start mb-3">
                <span class="question-number">${number}</span>
                <div class="flex-grow-1">
                    <span class="question-type ${getQuestionTypeClass(question.type)}">
                        ${getQuestionTypeLabel(question.type)}
                    </span>
    `;
    
    switch (question.type) {
        case 'multiple_choice':
            questionHtml += `
                <h5 class="mt-2">${question.question}</h5>
                <div class="mt-3">
                    ${Object.entries(question.options).map(([key, value]) => `
                        <div class="form-check mb-2">
                            <input class="form-check-input" type="radio" 
                                   name="q${number}" id="q${number}_${key}" disabled>
                            <label class="form-check-label" for="q${number}_${key}">
                                ${key}) ${value}
                            </label>
                        </div>
                    `).join('')}
                </div>
                <div class="mt-3 text-success">
                    <strong>Answer:</strong> ${question.correct_answer}
                    ${question.explanation ? `<br><small class="text-muted">${question.explanation}</small>` : ''}
                </div>
            `;
            break;
            
        case 'true_false':
            questionHtml += `
                <h5 class="mt-2">${question.statement}</h5>
                <div class="mt-3">
                    <div class="form-check form-check-inline">
                        <input class="form-check-input" type="radio" 
                               name="q${number}" id="q${number}_true" disabled>
                        <label class="form-check-label" for="q${number}_true">True</label>
                    </div>
                    <div class="form-check form-check-inline">
                        <input class="form-check-input" type="radio" 
                               name="q${number}" id="q${number}_false" disabled>
                        <label class="form-check-label" for="q${number}_false">False</label>
                    </div>
                </div>
                <div class="mt-3 text-success">
                    <strong>Answer:</strong> ${question.correct_answer ? 'True' : 'False'}
                    ${question.explanation ? `<br><small class="text-muted">${question.explanation}</small>` : ''}
                </div>
            `;
            break;
            
        case 'fill_in_blank':
            questionHtml += `
                <h5 class="mt-2">${question.question}</h5>
                <div class="mt-3 text-success">
                    <strong>Answer:</strong> ${question.answer}
                    ${question.alternatives && question.alternatives.length > 0 ? 
                        `<br><small class="text-muted">Also acceptable: ${question.alternatives.join(', ')}</small>` : ''}
                </div>
            `;
            break;
            
        case 'short_answer':
            questionHtml += `
                <h5 class="mt-2">${question.question}</h5>
                <div class="mt-3">
                    <textarea class="form-control" rows="3" placeholder="Your answer here..." disabled></textarea>
                </div>
                <div class="mt-3 text-success">
                    <strong>Model Answer:</strong> ${question.model_answer}
                    ${question.key_points && question.key_points.length > 0 ? 
                        `<br><small class="text-muted">Key points: ${question.key_points.join(', ')}</small>` : ''}
                </div>
            `;
            break;
            
        case 'essay':
            questionHtml += `
                <h5 class="mt-2">${question.question}</h5>
                <div class="mt-3">
                    <textarea class="form-control" rows="5" placeholder="Your essay here..." disabled></textarea>
                </div>
                <div class="mt-3 text-info">
                    <strong>Expected Outline:</strong> ${question.expected_outline}
                    ${question.grading_criteria ? 
                        `<br><small class="text-muted">Grading criteria: ${question.grading_criteria}</small>` : ''}
                </div>
            `;
            break;
    }
    
    questionHtml += `
                </div>
            </div>
        </div>
    `;
    
    return questionHtml;
}

// Get question type class for styling
function getQuestionTypeClass(type) {
    const typeClasses = {
        'multiple_choice': 'multiple-choice',
        'true_false': 'true-false',
        'fill_in_blank': 'fill-blank',
        'short_answer': 'short-answer',
        'essay': 'essay'
    };
    return typeClasses[type] || '';
}

// Get question type label
function getQuestionTypeLabel(type) {
    const typeLabels = {
        'multiple_choice': 'Multiple Choice',
        'true_false': 'True/False',
        'fill_in_blank': 'Fill in the Blank',
        'short_answer': 'Short Answer',
        'essay': 'Essay'
    };
    return typeLabels[type] || type;
}

// Download quiz
async function downloadQuiz(format) {
    if (!currentQuiz) {
        showError('No quiz available to download.');
        return;
    }
    
    try {
        const response = await fetch('/api/export-quiz', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                quiz: currentQuiz,
                format: format
            })
        });
        
        if (!response.ok) {
            throw new Error('Failed to export quiz');
        }
        
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `quiz_${new Date().getTime()}.${format === 'json' ? 'json' : 'txt'}`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
        
    } catch (error) {
        showError(error.message);
    }
}

// Show error message
function showError(message) {
    $('#errorMessage').text(message);
    $('#errorAlert').show();
    
    // Auto-hide after 5 seconds
    setTimeout(() => {
        $('#errorAlert').fadeOut();
    }, 5000);
}