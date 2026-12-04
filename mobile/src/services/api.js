import AsyncStorage from '@react-native-async-storage/async-storage';
import { UploadType } from 'expo-file-system';

const API_BASE_URL = 'http://10.0.2.2:8000/api';

export async function apiRequest(endpoint, options = {}) {
  const token = await AsyncStorage.getItem('access_token');

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers: {
      ...(options.body instanceof FormData ? {} : {
        'Content-Type': 'application/json',
      }),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const message = Array.isArray(data.detail)
      ? data.detail.map((item) => item.msg).join('\n')
      : data.detail || 'Something went wrong';

    throw new Error(message);
  }

  return data;
}

export async function uploadDocument(subjectId, file) {
  const token = await AsyncStorage.getItem('access_token');

  const response = await file.upload(
    `${API_BASE_URL}/documents/upload`,
    {
      httpMethod: 'POST',
      uploadType: UploadType.MULTIPART,
      fieldName: 'file',
      mimeType: 'application/pdf',
      parameters: {
        subject_id: String(subjectId),
      },
      headers: token
        ? { Authorization: `Bearer ${token}` }
        : {},
    }
  );

  const data = JSON.parse(response.body || '{}');

  if (response.status < 200 || response.status >= 300) {
    throw new Error(
      typeof data.detail === 'string'
        ? data.detail
        : 'PDF upload failed'
    );
  }

  return data;
}

export async function loginUser(email, password) {
  const data = await apiRequest('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email: String(email ?? '').replace(/\u0000/g, '').trim().toLowerCase(), password }),
  });

  await AsyncStorage.setItem('access_token', data.access_token);
  return data;
}

export async function registerUser(full_name, email, password) {
  return apiRequest('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ full_name, email: String(email ?? '').replace(/\u0000/g, '').trim().toLowerCase(), password }),
  });
}

export async function getCurrentUser() {
  return apiRequest('/auth/me');
}

export async function logoutUser() {
  await AsyncStorage.removeItem('access_token');
}

