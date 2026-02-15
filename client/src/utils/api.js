/**
 * API utility with error handling and retry logic
 */

/**
 * Retry configuration for different types of requests
 */
const RETRY_CONFIG = {
  upload: {
    maxRetries: 3,
    baseDelay: 1000,
    maxDelay: 5000,
  },
  fetch: {
    maxRetries: 2,
    baseDelay: 500,
    maxDelay: 2000,
  },
  mutation: {
    maxRetries: 1,
    baseDelay: 500,
    maxDelay: 1000,
  },
};

/**
 * Sleep utility for retry delays
 */
const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms));

/**
 * Calculate exponential backoff delay
 */
const getRetryDelay = (attempt, baseDelay, maxDelay) => {
  const delay = Math.min(baseDelay * Math.pow(2, attempt), maxDelay);
  // Add jitter to prevent thundering herd
  return delay + Math.random() * 1000;
};

/**
 * Check if error is retryable
 */
const isRetryableError = (error, response) => {
  // Network errors are retryable
  if (!response) return true;
  
  // Server errors (5xx) are retryable
  if (response.status >= 500) return true;
  
  // Rate limiting (429) is retryable
  if (response.status === 429) return true;
  
  // Timeout errors are retryable
  if (error.name === 'AbortError') return true;
  
  // Client errors (4xx) are not retryable (except 408 Request Timeout)
  if (response.status === 408) return true;
  
  return false;
};

/**
 * Check if the browser is online
 */
const isOnline = () => {
  return navigator.onLine;
};

/**
 * Parse error response and return user-friendly message
 */
const parseErrorMessage = async (response) => {
  try {
    const data = await response.json();
    return data.error?.message || data.message || 'An error occurred';
  } catch {
    // If response is not JSON, return status text
    return response.statusText || 'An error occurred';
  }
};

/**
 * Make API request with retry logic
 * 
 * @param {string} url - API endpoint URL
 * @param {object} options - Fetch options
 * @param {string} retryType - Type of retry config to use ('upload', 'fetch', 'mutation')
 * @param {function} onRetry - Callback for retry attempts
 * @returns {Promise<Response>}
 */
export const fetchWithRetry = async (
  url,
  options = {},
  retryType = 'fetch',
  onRetry = null
) => {
  const config = RETRY_CONFIG[retryType] || RETRY_CONFIG.fetch;
  let lastError = null;
  let lastResponse = null;

  // Add Authorization header if session exists
  const sessionId = localStorage.getItem('session_id');
  if (sessionId && options.headers) {
    options.headers['Authorization'] = `Bearer ${sessionId}`;
  } else if (sessionId) {
    options.headers = {
      ...options.headers,
      'Authorization': `Bearer ${sessionId}`,
    };
  }

  for (let attempt = 0; attempt <= config.maxRetries; attempt++) {
    try {
      // Check if browser is offline before attempting request
      if (!isOnline()) {
        throw new Error('No internet connection');
      }

      const response = await fetch(url, options);
      
      // If successful, return response
      if (response.ok) {
        return response;
      }
      
      // Store response for error handling
      lastResponse = response;
      
      // Check if we should retry
      if (attempt < config.maxRetries && isRetryableError(null, response)) {
        const delay = getRetryDelay(attempt, config.baseDelay, config.maxDelay);
        
        if (onRetry) {
          onRetry(attempt + 1, config.maxRetries, delay);
        }
        
        await sleep(delay);
        continue;
      }
      
      // Not retryable or max retries reached, throw error
      const errorMessage = await parseErrorMessage(response);
      const error = new Error(errorMessage);
      error.response = response;
      error.status = response.status;
      throw error;
      
    } catch (error) {
      lastError = error;
      
      // If it's our custom error with response, rethrow it
      if (error.response) {
        throw error;
      }
      
      // Network error or other exception
      if (attempt < config.maxRetries && isRetryableError(error, null)) {
        const delay = getRetryDelay(attempt, config.baseDelay, config.maxDelay);
        
        if (onRetry) {
          onRetry(attempt + 1, config.maxRetries, delay);
        }
        
        await sleep(delay);
        continue;
      }
      
      // Max retries reached or not retryable
      throw error;
    }
  }
  
  // Should not reach here, but just in case
  throw lastError || new Error('Request failed');
};

/**
 * Get user-friendly error message based on error type
 */
export const getUserFriendlyError = (error) => {
  // Check if browser is offline
  if (!navigator.onLine) {
    return 'No internet connection. Please check your network.';
  }

  // Network errors
  if (!error.response && (error.message === 'Failed to fetch' || error.name === 'TypeError')) {
    return 'Unable to connect to server. Please check your connection.';
  }
  
  // No internet connection error
  if (error.message === 'No internet connection') {
    return 'No internet connection. Please check your network.';
  }
  
  // Timeout errors
  if (error.name === 'AbortError') {
    return 'Request timed out. Please try again.';
  }
  
  // HTTP status errors
  if (error.status) {
    switch (error.status) {
      case 400:
        return error.message || 'Invalid request. Please check your input.';
      case 401:
        return 'Session expired. Please log in again.';
      case 403:
        return 'You do not have permission to perform this action.';
      case 404:
        return 'The requested resource was not found.';
      case 408:
        return 'Request timed out. Please try again.';
      case 409:
        return error.message || 'This action conflicts with existing data.';
      case 413:
        return 'File is too large. Please select a smaller file.';
      case 415:
        return 'File format not supported. Please select a different file.';
      case 429:
        return 'Too many requests. Please wait a moment and try again.';
      case 500:
      case 502:
      case 503:
      case 504:
        return 'Server error. Please try again later.';
      default:
        return error.message || 'An unexpected error occurred.';
    }
  }
  
  // Default to error message
  return error.message || 'An unexpected error occurred.';
};

/**
 * Upload file with progress tracking and retry logic
 */
export const uploadFile = async (url, file, options = {}, onProgress = null, onRetry = null) => {
  const formData = new FormData();
  formData.append(options.fieldName || 'file', file);
  
  // Add any additional fields
  if (options.additionalFields) {
    Object.entries(options.additionalFields).forEach(([key, value]) => {
      formData.append(key, value);
    });
  }
  
  // Add Authorization header if session exists
  const sessionId = localStorage.getItem('session_id');
  const headers = {};
  if (sessionId) {
    headers['Authorization'] = `Bearer ${sessionId}`;
  }
  
  const fetchOptions = {
    method: 'POST',
    credentials: 'include',
    headers,
    body: formData,
    ...options.fetchOptions,
  };
  
  // Note: Progress tracking with fetch API is limited
  // For better progress tracking, consider using XMLHttpRequest
  
  return fetchWithRetry(url, fetchOptions, 'upload', onRetry);
};
