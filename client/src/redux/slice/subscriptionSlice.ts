import { axiosClient } from "@/helper/axiosClient";
import type {
  ISubscription,
  IPlan,
  ICreatePlan,
  IStudentGroupSubscription,
  ITeacherSubscriptionStats,
  ITeacherAnalytics,
} from "@/types/subscription";
import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import type { PayloadAction } from "@reduxjs/toolkit";
import { AxiosError } from "axios";

export const fetchSubscription = createAsyncThunk(
  "subscription/plans",
  async (_, thunkApi) => {
    try {
      const response = await axiosClient.get("/subscription/me");
      return response.data;
    } catch (error) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ??
            error.message ??
            "Fetching subscription failed"
        );
      }
      return thunkApi.rejectWithValue("Fetching subscription failed");
    }
  }
);

export const createSubscriptionPlan = createAsyncThunk(
  "subscription/createPlan",
  async (data: ICreatePlan, thunkApi) => {
    try {
      const response = await axiosClient.post(`/subscription/plan`, data);
      return response.data;
    } catch (error) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ??
            error.message ??
            "Creating plan failed"
        );
      }
      return thunkApi.rejectWithValue("Creating plan failed");
    }
  }
);

export const updateSubscriptionPlan = createAsyncThunk(
  "subscription/updatePlan",
  async (
    { plan_id, data }: { plan_id: string; data: Partial<IPlan> },
    thunkApi
  ) => {
    try {
      const response = await axiosClient.put(`/subscription/${plan_id}`, data);
      return response.data;
    } catch (error) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ??
            error.message ??
            "Updating plan failed"
        );
      }
      return thunkApi.rejectWithValue("Updating plan failed");
    }
  }
);

export const deleteSubscriptionPlan = createAsyncThunk(
  "subscription/deletePlan",
  async (plan_id: string, thunkApi) => {
    try {
      const response = await axiosClient.delete(`/subscription/${plan_id}`);
      return response.data;
    } catch (error) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ??
            error.message ??
            "Deleting plan failed"
        );
      }
      return thunkApi.rejectWithValue("Deleting plan failed");
    }
  }
);

export const fetchStudentSubscriptionPlans = createAsyncThunk(
  "subscription/studentPlans",
  async (_, thunkApi) => {
    try {
      const response = await axiosClient.get("/subscription/");
      return response.data;
    } catch (error) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ??
            error.message ??
            "Fetching student plans failed"
        );
      }
      return thunkApi.rejectWithValue("Fetching student plans failed");
    }
  }
);

export const cancelSubscription = createAsyncThunk(
  "subscription/cancel",
  async (groupId: string, thunkApi) => {
    try {
      const response = await axiosClient.post(`/subscription/cancel/${groupId}`);
      return { groupId, data: response.data };
    } catch (error) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ??
            error.message ??
            "Cancelling subscription failed"
        );
      }
      return thunkApi.rejectWithValue("Cancelling subscription failed");
    }
  }
);

export const teacherSubscriptionStats = createAsyncThunk(
  "subscription/stats",
  async (_, thunkApi) => {
    try {
      const response = await axiosClient.get("/subscription/stats");
      return response.data;
    } catch (error) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ??
            error.message ??
            "Fetching stats failed"
        );
      }
    }
  }
);

export const fetchSubscriptionAnalytics = createAsyncThunk(
  "subscription/analytics",
  async (_, thunkApi) => {
    try {
      const response = await axiosClient.get("/subscription/analytics");
      return response.data;
    } catch (error) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ??
            error.message ??
            "Fetching analytics failed"
        );
      }
    }
  }
);

interface SubscriptionState {
  loading: boolean;
  error: string | null;
  subscription: ISubscription | null;
  plans: IPlan[];
  stats: ITeacherSubscriptionStats | null;
  analytics: ITeacherAnalytics | null;
  studentGroups: IStudentGroupSubscription[];
}

const initialState: SubscriptionState = {
  loading: false,
  error: null,
  subscription: null,
  plans: [],
  stats: null,
  analytics: null,
  studentGroups: [],
};

const subscriptionSlice = createSlice({
  name: "subscription",
  initialState,
  reducers: {
    addPlan: (state, action: PayloadAction<IPlan>) => {
      state.plans.push(action.payload);
    },
  },
  extraReducers: (builder) => {
    // Fetch Plans
    builder.addCase(fetchSubscription.pending, (state) => {
      state.loading = true;
      state.error = null;
    });
    builder.addCase(
      fetchSubscription.fulfilled,
      (state, action: PayloadAction<IPlan[]>) => {
        state.loading = false;
        state.plans = action.payload;
      }
    );
    builder.addCase(fetchSubscription.rejected, (state, action) => {
      state.loading = false;
      state.error = action.payload as string;
    });

    // Update Plan
    builder.addCase(updateSubscriptionPlan.fulfilled, (state, action) => {
      if (action.payload) {
        const { planId, data } = action.payload;
        const index = state.plans.findIndex((p) => p.id === planId);
        if (index !== -1) {
          state.plans[index] = { ...state.plans[index], ...data };
        }
      }
    });

    // Delete Plan
    builder.addCase(deleteSubscriptionPlan.fulfilled, (state, action) => {
      state.plans = state.plans.filter((p) => p.id !== action.meta.arg);
    });

    // Fetch Student Plans
    builder.addCase(fetchStudentSubscriptionPlans.pending, (state) => {
      state.loading = true;
      state.error = null;
    });
    builder.addCase(
      fetchStudentSubscriptionPlans.fulfilled,
      (state, action: PayloadAction<IStudentGroupSubscription[]>) => {
        state.loading = false;
        state.studentGroups = action.payload;
      }
    );
    builder.addCase(fetchStudentSubscriptionPlans.rejected, (state, action) => {
      state.loading = false;
      state.error = action.payload as string;
    });

    // Cancel Subscription
    builder.addCase(cancelSubscription.fulfilled, (state, action) => {
      if (action.payload) {
        const item = state.studentGroups.find(
          (g) => g.group.id === action.payload.groupId
        );
        if (item && item.subscription) {
          item.subscription.is_active = false;
        }
      }
    });

    // Fetch Stats
    builder.addCase(teacherSubscriptionStats.pending, (state) => {
      state.loading = true;
      state.error = null;
    });
    builder.addCase(
      teacherSubscriptionStats.fulfilled,
      (state, action: PayloadAction<ITeacherSubscriptionStats>) => {
        state.loading = false;
        state.stats = action.payload;
      }
    );
    builder.addCase(teacherSubscriptionStats.rejected, (state, action) => {
      state.loading = false;
      state.error = action.payload as string;
    });

    // Fetch Analytics
    builder.addCase(fetchSubscriptionAnalytics.pending, (state) => {
      state.loading = true;
      state.error = null;
    });
    builder.addCase(
      fetchSubscriptionAnalytics.fulfilled,
      (state, action: PayloadAction<ITeacherAnalytics>) => {
        state.loading = false;
        state.analytics = action.payload;
      }
    );
    builder.addCase(fetchSubscriptionAnalytics.rejected, (state, action) => {
      state.loading = false;
      state.error = action.payload as string;
    });
  },
});

export const { addPlan } = subscriptionSlice.actions;
export default subscriptionSlice.reducer;
