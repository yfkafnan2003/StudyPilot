import React, { useCallback, useState } from 'react';
import {
  View,
  Text,
  ScrollView,
  StyleSheet,
  ActivityIndicator,
  Pressable,
  Alert,
} from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import {
  apiRequest,
  getCurrentUser,
  logoutUser,
} from '../../services/api';

export default function ProfileScreen({ navigation }) {
  const [user, setUser] = useState(null);
  const [stats, setStats] = useState({
    subjects: 0,
    quizzes: 0,
    studyHours: 0,
  });
  const [loading, setLoading] = useState(true);
  const [loggingOut, setLoggingOut] = useState(false);

  const loadProfile = useCallback(async () => {
    try {
      const results = await Promise.allSettled([
        getCurrentUser(),
        apiRequest('/subjects/'),
        apiRequest('/quizzes/'),
        apiRequest('/progress/'),
      ]);

      if (results[0].status === 'fulfilled') {
        setUser(results[0].value);
      }

      const subjects =
        results[1].status === 'fulfilled' &&
        Array.isArray(results[1].value)
          ? results[1].value
          : [];

      const quizzes =
        results[2].status === 'fulfilled' &&
        Array.isArray(results[2].value)
          ? results[2].value
          : [];

      const progress =
        results[3].status === 'fulfilled' &&
        Array.isArray(results[3].value)
          ? results[3].value
          : [];

      const totalMinutes = progress.reduce(
        (total, entry) => total + (entry.study_minutes || 0),
        0
      );

      setStats({
        subjects: subjects.length,
        quizzes: quizzes.length,
        studyHours: Math.round((totalMinutes / 60) * 10) / 10,
      });
    } catch (error) {
      Alert.alert('Error', error.message || 'Could not load profile.');
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      loadProfile();
    }, [loadProfile])
  );

  const handleLogout = () => {
    Alert.alert(
      'Log out',
      'Are you sure you want to log out?',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Log out',
          style: 'destructive',
          onPress: async () => {
            setLoggingOut(true);
            try {
              await logoutUser();
              navigation.getParent()?.reset({
                index: 0,
                routes: [{ name: 'Welcome' }],
              });
            } catch (error) {
              Alert.alert('Error', 'Could not log out. Please try again.');
            } finally {
              setLoggingOut(false);
            }
          },
        },
      ]
    );
  };

  const displayName = user?.full_name || user?.name || 'Student';
  const initial = displayName.charAt(0).toUpperCase();

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#2563EB" />
      </View>
    );
  }

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.content}
    >
      <Text style={styles.heading}>My Profile</Text>
      <Text style={styles.subtitle}>
        Manage your StudyPilot account.
      </Text>

      <View style={styles.profileCard}>
        <View style={styles.avatar}>
          <Text style={styles.avatarText}>{initial}</Text>
        </View>

        <Text style={styles.name}>{displayName}</Text>
        <Text style={styles.email}>
          {user?.email || 'Email unavailable'}
        </Text>
        <Text style={styles.role}>StudyPilot Learner</Text>
      </View>

      <Text style={styles.sectionTitle}>Learning Overview</Text>

      <View style={styles.statsContainer}>
        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.subjects}</Text>
          <Text style={styles.statLabel}>Subjects</Text>
        </View>

        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.quizzes}</Text>
          <Text style={styles.statLabel}>Quizzes</Text>
        </View>

        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.studyHours}</Text>
          <Text style={styles.statLabel}>Study Hours</Text>
        </View>
      </View>

      <Text style={styles.sectionTitle}>Account Information</Text>

      <View style={styles.infoCard}>
        <View style={styles.infoRow}>
          <Text style={styles.infoLabel}>Account Type</Text>
          <Text style={styles.infoValue}>Student</Text>
        </View>

        <View style={styles.separator} />

        <View style={styles.infoRow}>
          <Text style={styles.infoLabel}>Email</Text>
          <Text style={styles.infoValue} numberOfLines={1}>
            {user?.email || 'Unavailable'}
          </Text>
        </View>

        <View style={styles.separator} />

        <View style={styles.infoRow}>
          <Text style={styles.infoLabel}>App</Text>
          <Text style={styles.infoValue}>StudyPilot AI</Text>
        </View>

        <View style={styles.separator} />

        <View style={styles.infoRow}>
          <Text style={styles.infoLabel}>Version</Text>
          <Text style={styles.infoValue}>1.0.0</Text>
        </View>
      </View>

      <Text style={styles.sectionTitle}>Preferences</Text>

      <View style={styles.infoCard}>
        <View style={styles.preferenceRow}>
          <Text style={styles.preferenceTitle}>Notifications</Text>
          <Text style={styles.preferenceDescription}>
            Notification settings will be available later.
          </Text>
        </View>

        <View style={styles.separator} />

        <View style={styles.preferenceRow}>
          <Text style={styles.preferenceTitle}>Privacy</Text>
          <Text style={styles.preferenceDescription}>
            Privacy controls will be available later.
          </Text>
        </View>
      </View>

      <Pressable
        style={[styles.logoutButton, loggingOut && styles.disabledButton]}
        onPress={handleLogout}
        disabled={loggingOut}
      >
        {loggingOut ? (
          <ActivityIndicator color="#FFFFFF" />
        ) : (
          <Text style={styles.logoutText}>Log Out</Text>
        )}
      </Pressable>

      <Text style={styles.footer}>
        Keep learning. Keep growing.
      </Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F8FAFC',
  },
  content: {
    padding: 20,
    paddingTop: 55,
    paddingBottom: 35,
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#F8FAFC',
  },
  heading: {
    fontSize: 27,
    fontWeight: 'bold',
    color: '#0F172A',
  },
  subtitle: {
    fontSize: 14,
    color: '#64748B',
    marginTop: 7,
    marginBottom: 25,
  },
  profileCard: {
    backgroundColor: '#FFFFFF',
    borderRadius: 18,
    padding: 25,
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#E2E8F0',
    marginBottom: 28,
  },
  avatar: {
    width: 85,
    height: 85,
    borderRadius: 43,
    backgroundColor: '#DBEAFE',
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 13,
  },
  avatarText: {
    fontSize: 35,
    fontWeight: 'bold',
    color: '#2563EB',
  },
  name: {
    fontSize: 21,
    fontWeight: 'bold',
    color: '#0F172A',
  },
  email: {
    fontSize: 13,
    color: '#64748B',
    marginTop: 5,
  },
  role: {
    fontSize: 13,
    color: '#64748B',
    marginTop: 5,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#0F172A',
    marginBottom: 13,
  },
  statsContainer: {
    flexDirection: 'row',
    gap: 10,
    marginBottom: 28,
  },
  statCard: {
    flex: 1,
    backgroundColor: '#FFFFFF',
    borderRadius: 14,
    paddingVertical: 19,
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#E2E8F0',
  },
  statNumber: {
    fontSize: 23,
    fontWeight: 'bold',
    color: '#2563EB',
  },
  statLabel: {
    fontSize: 11,
    color: '#64748B',
    marginTop: 5,
  },
  infoCard: {
    backgroundColor: '#FFFFFF',
    borderRadius: 14,
    paddingHorizontal: 17,
    borderWidth: 1,
    borderColor: '#E2E8F0',
    marginBottom: 28,
  },
  infoRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 17,
    gap: 12,
  },
  infoLabel: {
    fontSize: 14,
    color: '#64748B',
  },
  infoValue: {
    flexShrink: 1,
    fontSize: 14,
    fontWeight: '600',
    color: '#0F172A',
    textAlign: 'right',
  },
  separator: {
    height: 1,
    backgroundColor: '#E2E8F0',
  },
  preferenceRow: {
    paddingVertical: 16,
  },
  preferenceTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: '#0F172A',
  },
  preferenceDescription: {
    fontSize: 12,
    color: '#64748B',
    marginTop: 5,
  },
  logoutButton: {
    backgroundColor: '#DC2626',
    padding: 16,
    borderRadius: 12,
    alignItems: 'center',
  },
  disabledButton: {
    opacity: 0.6,
  },
  logoutText: {
    color: '#FFFFFF',
    fontWeight: 'bold',
    fontSize: 15,
  },
  footer: {
    textAlign: 'center',
    color: '#94A3B8',
    fontSize: 12,
    marginTop: 25,
  },
});
