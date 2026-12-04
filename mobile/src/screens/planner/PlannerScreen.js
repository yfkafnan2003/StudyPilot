import React, { useCallback, useEffect, useState } from "react";
import {
  ActivityIndicator,
  Alert,
  FlatList,
  RefreshControl,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from "react-native";
import { apiRequest } from "../../services/api";

export default function PlannerScreen() {
  const [tasks, setTasks] = useState([]);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  const loadTasks = useCallback(async () => {
    try {
      const data = await apiRequest("/planner/");
      setTasks(Array.isArray(data) ? data : []);
    } catch (error) {
      Alert.alert("Error", error.message || "Could not load planner tasks.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadTasks();
  }, [loadTasks]);

  const addTask = async () => {
    if (!title.trim()) {
      Alert.alert("Missing title", "Enter a task title first.");
      return;
    }

    setSaving(true);

    try {
      const newTask = await apiRequest("/planner/", {
        method: "POST",
        body: JSON.stringify({
          title: title.trim(),
          description: description.trim() || null,
          due_date: null,
        }),
      });

      setTasks((current) => [...current, newTask]);
      setTitle("");
      setDescription("");
    } catch (error) {
      Alert.alert("Error", error.message || "Could not create task.");
    } finally {
      setSaving(false);
    }
  };

  const toggleTask = async (task) => {
    try {
      const updatedTask = await apiRequest(`/planner/${task.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          is_completed: !task.is_completed,
        }),
      });

      setTasks((current) =>
        current.map((item) =>
          item.id === task.id ? updatedTask : item
        )
      );
    } catch (error) {
      Alert.alert("Error", error.message || "Could not update task.");
    }
  };

  const deleteTask = (task) => {
    Alert.alert("Delete task", `Delete "${task.title}"?`, [
      { text: "Cancel", style: "cancel" },
      {
        text: "Delete",
        style: "destructive",
        onPress: async () => {
          try {
            await apiRequest(`/planner/${task.id}`, {
              method: "DELETE",
            });

            setTasks((current) =>
              current.filter((item) => item.id !== task.id)
            );
          } catch (error) {
            Alert.alert("Error", error.message || "Could not delete task.");
          }
        },
      },
    ]);
  };

  const onRefresh = () => {
    setRefreshing(true);
    loadTasks();
  };

  const renderTask = ({ item }) => (
    <View style={styles.taskCard}>
      <TouchableOpacity
        style={styles.taskContent}
        onPress={() => toggleTask(item)}
      >
        <View
          style={[
            styles.checkbox,
            item.is_completed && styles.checkboxCompleted,
          ]}
        >
          {item.is_completed ? (
            <Text style={styles.checkmark}>?</Text>
          ) : null}
        </View>

        <View style={styles.taskText}>
          <Text
            style={[
              styles.taskTitle,
              item.is_completed && styles.completedText,
            ]}
          >
            {item.title}
          </Text>

          {item.description ? (
            <Text style={styles.taskDescription}>
              {item.description}
            </Text>
          ) : null}
        </View>
      </TouchableOpacity>

      <TouchableOpacity
        style={styles.deleteButton}
        onPress={() => deleteTask(item)}
      >
        <Text style={styles.deleteText}>Delete</Text>
      </TouchableOpacity>
    </View>
  );

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#4F46E5" />
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <Text style={styles.heading}>Study Planner</Text>
      <Text style={styles.subtitle}>
        Organize your study tasks and track completion.
      </Text>

      <View style={styles.form}>
        <TextInput
          style={styles.input}
          placeholder="Task title"
          placeholderTextColor="#94A3B8"
          value={title}
          onChangeText={setTitle}
        />

        <TextInput
          style={[styles.input, styles.descriptionInput]}
          placeholder="Description (optional)"
          placeholderTextColor="#94A3B8"
          value={description}
          onChangeText={setDescription}
          multiline
        />

        <TouchableOpacity
          style={[styles.addButton, saving && styles.disabledButton]}
          onPress={addTask}
          disabled={saving}
        >
          {saving ? (
            <ActivityIndicator color="#FFFFFF" />
          ) : (
            <Text style={styles.addButtonText}>Add Task</Text>
          )}
        </TouchableOpacity>
      </View>

      <View style={styles.summary}>
        <Text style={styles.summaryText}>
          {tasks.filter((task) => task.is_completed).length} completed
        </Text>
        <Text style={styles.summaryText}>
          {tasks.filter((task) => !task.is_completed).length} remaining
        </Text>
      </View>

      <FlatList
        data={tasks}
        keyExtractor={(item) => String(item.id)}
        renderItem={renderTask}
        contentContainerStyle={styles.list}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={onRefresh}
          />
        }
        ListEmptyComponent={
          <Text style={styles.emptyText}>
            No tasks yet. Add your first study task above.
          </Text>
        }
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#F8FAFC",
    padding: 20,
  },
  center: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
    backgroundColor: "#F8FAFC",
  },
  heading: {
    fontSize: 26,
    fontWeight: "bold",
    color: "#0F172A",
  },
  subtitle: {
    color: "#64748B",
    marginTop: 6,
    marginBottom: 20,
  },
  form: {
    backgroundColor: "#FFFFFF",
    padding: 16,
    borderRadius: 14,
    marginBottom: 18,
  },
  input: {
    backgroundColor: "#F1F5F9",
    borderRadius: 10,
    padding: 13,
    color: "#0F172A",
    marginBottom: 10,
  },
  descriptionInput: {
    minHeight: 65,
    textAlignVertical: "top",
  },
  addButton: {
    backgroundColor: "#4F46E5",
    padding: 14,
    borderRadius: 10,
    alignItems: "center",
  },
  disabledButton: {
    opacity: 0.6,
  },
  addButtonText: {
    color: "#FFFFFF",
    fontWeight: "bold",
  },
  summary: {
    flexDirection: "row",
    justifyContent: "space-between",
    marginBottom: 12,
  },
  summaryText: {
    color: "#475569",
    fontWeight: "600",
  },
  list: {
    paddingBottom: 30,
    flexGrow: 1,
  },
  taskCard: {
    backgroundColor: "#FFFFFF",
    borderRadius: 12,
    padding: 14,
    marginBottom: 10,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  taskContent: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
  },
  checkbox: {
    width: 23,
    height: 23,
    borderRadius: 6,
    borderWidth: 2,
    borderColor: "#94A3B8",
    alignItems: "center",
    justifyContent: "center",
    marginRight: 12,
  },
  checkboxCompleted: {
    backgroundColor: "#4F46E5",
    borderColor: "#4F46E5",
  },
  checkmark: {
    color: "#FFFFFF",
    fontWeight: "bold",
  },
  taskText: {
    flex: 1,
  },
  taskTitle: {
    fontSize: 15,
    fontWeight: "600",
    color: "#0F172A",
  },
  completedText: {
    color: "#94A3B8",
    textDecorationLine: "line-through",
  },
  taskDescription: {
    color: "#64748B",
    marginTop: 4,
    fontSize: 13,
  },
  deleteButton: {
    paddingVertical: 8,
    paddingHorizontal: 10,
  },
  deleteText: {
    color: "#DC2626",
    fontWeight: "600",
  },
  emptyText: {
    textAlign: "center",
    color: "#94A3B8",
    marginTop: 35,
  },
});
