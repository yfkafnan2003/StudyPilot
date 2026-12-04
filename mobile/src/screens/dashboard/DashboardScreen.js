import React, { useCallback, useState } from 'react';
import {
  View,
  Text,
  ScrollView,
  Pressable,
  StyleSheet,
  ActivityIndicator,
  RefreshControl,
} from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { apiRequest } from '../../services/api';
import { Feather } from '@expo/vector-icons';

const quickActions = [
  {
    title: 'My Subjects',
    subtitle: 'Organize your subjects',
    icon: 'book-open',
    screen: 'Subjects',
  },
  {
    title: 'AI Assistant',
    subtitle: 'Ask questions and learn',
    icon: 'message-circle',
    screen: 'Assistant',
  },
  {
    title: 'Study Planner',
    subtitle: 'Manage your study schedule',
    icon: 'calendar',
    screen: 'Planner',
  },
  {
    title: 'Practice Quiz',
    subtitle: 'Test your knowledge',
    icon: 'clipboard',
    screen: 'Flashcards',
  },
];

export default function DashboardScreen({ navigation }) {
  const [stats, setStats] = useState({
    subjects: 0,
    materials: 0,
    completedTasks: 0,
  });
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const loadDashboard = useCallback(async () => {
    try {
      const results = await Promise.allSettled([
        apiRequest('/subjects/'),
        apiRequest('/documents/'),
        apiRequest('/planner/'),
      ]);

      const subjects =
        results[0].status === 'fulfilled' && Array.isArray(results[0].value)
          ? results[0].value
          : [];

      const documents =
        results[1].status === 'fulfilled' && Array.isArray(results[1].value)
          ? results[1].value
          : [];

      const plannerTasks =
        results[2].status === 'fulfilled' && Array.isArray(results[2].value)
          ? results[2].value
          : [];

      setStats({
        subjects: subjects.length,
        materials: documents.length,
        completedTasks: plannerTasks.filter(
          (task) => task.is_completed
        ).length,
      });

      setTasks(
        plannerTasks
          .filter((task) => !task.is_completed)
          .slice(0, 3)
      );
    } catch (error) {
      console.log('Dashboard loading error:', error.message);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      loadDashboard();
    }, [loadDashboard])
  );

  const onRefresh = () => {
    setRefreshing(true);
    loadDashboard();
  };

  return (
    <ScrollView
      style={styles.container}
      showsVerticalScrollIndicator={false}
      refreshControl={
        <RefreshControl
          refreshing={refreshing}
          onRefresh={onRefresh}
        />
      }
    >
      <View style={styles.header}>
        <View>
          <Text style={styles.greeting}>Hello, Student</Text>
          <Text style={styles.heading}>Your Dashboard</Text>
        </View>

        <View style={styles.avatar}>
          <Text style={styles.avatarText}>S</Text>
        </View>
      </View>

      <View style={styles.welcomeCard}>
        <Text style={styles.welcomeTitle}>
          Ready to learn something new?
        </Text>
        <Text style={styles.welcomeDescription}>
          Stay organized, study smarter, and reach your learning goals with StudyPilot.
        </Text>
      </View>

      <Text style={styles.sectionTitle}>Your Overview</Text>

      <View style={styles.statsContainer}>
        <View style={styles.statCard}>
          <Feather name='book-open' size={22} color="#2563EB" style={styles.statIcon} />
          <Text style={styles.statNumber}>
            {loading ? '—' : stats.subjects}
          </Text>
          <Text style={styles.statLabel}>Subjects</Text>
        </View>

        <View style={styles.statCard}>
          <Feather name='file-text' size={22} color="#2563EB" style={styles.statIcon} />
          <Text style={styles.statNumber}>
            {loading ? '—' : stats.materials}
          </Text>
          <Text style={styles.statLabel}>Materials</Text>
        </View>

        <View style={styles.statCard}>
          <Feather name='check-circle' size={22} color="#2563EB" style={styles.statIcon} />
          <Text style={styles.statNumber}>
            {loading ? '—' : stats.completedTasks}
          </Text>
          <Text style={styles.statLabel}>Tasks Done</Text>
        </View>
      </View>

      <Text style={styles.sectionTitle}>Quick Actions</Text>

      {quickActions.map((action) => (
        <Pressable
          key={action.title}
          style={styles.actionCard}
          onPress={() => navigation.navigate(action.screen)}
        >
          <Feather name={action.icon} size={24} color="#2563EB" style={styles.actionIcon} />

          <View style={styles.actionContent}>
            <Text style={styles.actionTitle}>{action.title}</Text>
            <Text style={styles.actionSubtitle}>{action.subtitle}</Text>
          </View>

          <Feather name="chevron-right" size={22} color="#94A3B8" />
        </Pressable>
      ))}

      <View style={styles.planHeader}>
        <Text style={styles.sectionTitle}>Your Study Tasks</Text>
        <Pressable onPress={() => navigation.navigate('Planner')}>
          <Text style={styles.viewAll}>View all</Text>
        </Pressable>
      </View>

      <View style={styles.emptyCard}>
        {loading ? (
          <ActivityIndicator size="small" color="#2563EB" />
        ) : tasks.length > 0 ? (
          tasks.map((task) => (
            <View key={task.id} style={styles.taskRow}>
              <View style={styles.taskDot} />
              <View style={styles.taskContent}>
                <Text style={styles.taskTitle}>{task.title}</Text>
                {task.due_date ? (
                  <Text style={styles.taskDate}>
                    Due: {new Date(task.due_date).toLocaleDateString()}
                  </Text>
                ) : null}
              </View>
            </View>
          ))
        ) : (
          <>
            <Feather name="clipboard" size={36} color="#94A3B8" />
            <Text style={styles.emptyTitle}>No pending tasks</Text>
            <Text style={styles.emptyDescription}>
              Add study tasks to your planner and they will appear here.
            </Text>
          </>
        )}

        <Pressable
          style={styles.planButton}
          onPress={() => navigation.navigate('Planner')}
        >
          <Text style={styles.planButtonText}>Open Planner</Text>
        </Pressable>
      </View>

      <Text style={styles.footer}>
        Keep learning. Keep growing. ??
      </Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F8FAFC',
    paddingHorizontal: 20,
  },
  header: {
    marginTop: 55,
    marginBottom: 25,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  greeting: {
    fontSize: 15,
    color: '#64748B',
    marginBottom: 5,
  },
  heading: {
    fontSize: 26,
    fontWeight: 'bold',
    color: '#0F172A',
  },
  avatar: {
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: '#DBEAFE',
    justifyContent: 'center',
    alignItems: 'center',
  },
  avatarText: {
    fontSize: 21,
    fontWeight: 'bold',
    color: '#2563EB',
  },
  welcomeCard: {
    backgroundColor: '#2563EB',
    borderRadius: 18,
    padding: 22,
    marginBottom: 28,
  },
  welcomeTitle: {
    fontSize: 21,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginBottom: 10,
  },
  welcomeDescription: {
    fontSize: 14,
    lineHeight: 22,
    color: '#DBEAFE',
  },
  sectionTitle: {
    fontSize: 19,
    fontWeight: 'bold',
    color: '#0F172A',
    marginBottom: 15,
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
    paddingVertical: 17,
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#E2E8F0',
  },
  statIcon: {
    fontSize: 23,
    marginBottom: 8,
  },
  statNumber: {
    fontSize: 22,
    fontWeight: 'bold',
    color: '#2563EB',
  },
  statLabel: {
    fontSize: 11,
    color: '#64748B',
    marginTop: 4,
  },
  actionCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FFFFFF',
    borderRadius: 14,
    padding: 17,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#E2E8F0',
  },
  actionIcon: {
    fontSize: 28,
    marginRight: 15,
  },
  actionContent: {
    flex: 1,
  },
  actionTitle: {
    fontSize: 15,
    fontWeight: 'bold',
    color: '#0F172A',
  },
  actionSubtitle: {
    fontSize: 12,
    color: '#64748B',
    marginTop: 4,
  },
  arrow: {
    fontSize: 27,
    color: '#94A3B8',
  },
  planHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  viewAll: {
    color: '#2563EB',
    fontWeight: '600',
    marginBottom: 15,
  },
  emptyCard: {
    backgroundColor: '#FFFFFF',
    borderRadius: 16,
    padding: 22,
    borderWidth: 1,
    borderColor: '#E2E8F0',
  },
  emptyIcon: {
    fontSize: 35,
    textAlign: 'center',
    marginBottom: 10,
  },
  emptyTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#0F172A',
    textAlign: 'center',
  },
  emptyDescription: {
    fontSize: 13,
    color: '#64748B',
    textAlign: 'center',
    marginTop: 7,
    lineHeight: 20,
  },
  taskRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 10,
    borderBottomWidth: 1,
    borderBottomColor: '#F1F5F9',
  },
  taskDot: {
    width: 9,
    height: 9,
    borderRadius: 5,
    backgroundColor: '#2563EB',
    marginRight: 12,
  },
  taskContent: {
    flex: 1,
  },
  taskTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: '#0F172A',
  },
  taskDate: {
    fontSize: 12,
    color: '#64748B',
    marginTop: 3,
  },
  planButton: {
    backgroundColor: '#DBEAFE',
    paddingHorizontal: 20,
    paddingVertical: 11,
    borderRadius: 10,
    marginTop: 17,
    alignSelf: 'center',
  },
  planButtonText: {
    color: '#2563EB',
    fontWeight: 'bold',
  },
  footer: {
    textAlign: 'center',
    color: '#94A3B8',
    fontSize: 12,
    marginTop: 28,
    marginBottom: 30,
  },
});

