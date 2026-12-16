import { axiosClient } from "@/helper/axiosClient";
import type { IAssignment } from "@/types/assignment";
import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import type { PayloadAction } from "@reduxjs/toolkit";
import { AxiosError } from "axios";

export const fetchAssignments = createAsyncThunk(
  "assignments/fetchAll",
  async (_, thunkApi) => {
    try {
      const response = await axiosClient.get("/assignments/");
      return response.data;
    } catch (error: unknown) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ??
            error.message ??
            "Fetching assignments failed",
        );
      }
      return thunkApi.rejectWithValue("Fetching assignments failed");
    }
  },
);

export const fetchTeacherAssignments = createAsyncThunk(
  "assignments/fetchTeacherAssignments",
  async (_, thunkApi) => {
    try {
      const response = await axiosClient.get("/assignments/t-assignment");
      return response.data;
    } catch (error: unknown) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ??
            error.message ??
            "Fetching teacher assignments failed",
        );
      }
      return thunkApi.rejectWithValue("Fetching teacher assignments failed");
    }
  },
);

export const fetchAssignmentById = createAsyncThunk(
  "assignments/fetchById",
  async (id: string, thunkApi) => {
    try {
      const response = await axiosClient.get(`/assignments/${id}`);
      return response.data;
    } catch (error: unknown) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ??
            error.message ??
            "Fetching assignment failed",
        );
      }
      return thunkApi.rejectWithValue("Fetching assignment failed");
    }
  },
);

export const CreateAssignment = createAsyncThunk(
  "assignments/create",
  async (data: FormData, thunkApi) => {
    try {
      const response = await axiosClient.post("/assignments/", data, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });
      return response.data;
    } catch (error) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ??
            error.message ??
            "Creating assignment failed",
        );
      }
      return thunkApi.rejectWithValue("Creating assignment failed");
    }
  },
);

export const GenerateAssignmentById = createAsyncThunk(
  "assignments/generate",
  async (id: string, thunkApi) => {
    try {
      const response = await axiosClient.post(`/assignments/${id}`);
      return response.data;
    } catch (error) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ??
            error.message ??
            "Generating assignment failed",
        );
      }
      return thunkApi.rejectWithValue("Generating assignment failed");
    }
  },
);

export const DeleteAssignment = createAsyncThunk(
  "assignments/delete",
  async (id: string, thunkApi) => {
    try {
      const response = await axiosClient.delete(`/assignments/${id}`);
      return response.data;
    } catch (error) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ??
            error.message ??
            "Deleting assignment failed",
        );
      }
      return thunkApi.rejectWithValue("Deleting assignment failed");
    }
  },
);

export const TotalAssignment = createAsyncThunk(
  "assignment/total",
  async (_, thunkApi) => {
    try {
      const response = await axiosClient.get(
        "/assignments/teacher/total-assignments",
      );
      return response.data;
    } catch (error) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ??
            error.message ??
            "Fetching total assignments failed",
        );
      }
      return thunkApi.rejectWithValue("Fetching total assignments failed");
    }
  },
);

interface AssignmentState {
  assignments: IAssignment[];
  teacherAssignments: IAssignment[];
  currentAssignment: IAssignment | null;
  loading: boolean;
  error: string | null;
  totalAssignments: number;
}

interface TotalAssignmentResponse {
  total_assignments: number;
}

const initialState: AssignmentState = {
  assignments: [],
  teacherAssignments: [],
  currentAssignment: null,
  loading: false,
  error: null,
  totalAssignments: 0,
};

const assignmentSlice = createSlice({
  name: "assignments",
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder.addCase(fetchAssignments.pending, (state) => {
      state.loading = true;
      state.error = null;
    });
    builder.addCase(
      fetchAssignments.fulfilled,
      (state, action: PayloadAction<IAssignment[]>) => {
        state.assignments = action.payload;
        state.loading = false;
        state.error = null;
      },
    );
    builder.addCase(fetchAssignments.rejected, (state, action) => {
      state.loading = false;
      state.assignments = [];
      state.error = action.payload as string;
    });

    builder.addCase(fetchAssignmentById.pending, (state) => {
      state.loading = true;
      state.error = null;
    });
    builder.addCase(
      fetchAssignmentById.fulfilled,
      (state, action: PayloadAction<IAssignment>) => {
        state.currentAssignment = action.payload;
        state.loading = false;
        state.error = null;
      },
    );

    builder.addCase(fetchAssignmentById.rejected, (state, action) => {
      state.loading = false;
      state.currentAssignment = null;
      state.error = action.payload as string;
    });

    builder.addCase(CreateAssignment.pending, (state) => {
      state.loading = true;
      state.error = null;
    });

    builder.addCase(
      CreateAssignment.fulfilled,
      (state, action: PayloadAction<IAssignment>) => {
        state.assignments = [action.payload, ...state.assignments];
        state.teacherAssignments = [action.payload, ...state.teacherAssignments];
        state.loading = false;
        state.error = null;
      },
    );

    builder.addCase(CreateAssignment.rejected, (state, action) => {
      state.loading = false;
      state.error = action.payload as string;
    });

    builder.addCase(GenerateAssignmentById.pending, (state) => {
      state.loading = true;
      state.error = null;
    });

    builder.addCase(
      GenerateAssignmentById.fulfilled,
      (state, action: PayloadAction<any>) => {
        state.currentAssignment = action.payload;
        state.loading = false;
        state.error = null;
      },
    );

    builder.addCase(GenerateAssignmentById.rejected, (state, action) => {
      state.loading = false;
      state.error = action.payload as string;
    });

    builder.addCase(DeleteAssignment.pending, (state) => {
      state.loading = true;
      state.error = null;
    });

    builder.addCase(DeleteAssignment.fulfilled, (state, action) => {
      state.assignments = state.assignments.filter(
        (assignment) => assignment.id !== action.meta.arg,
      );
      state.teacherAssignments = state.teacherAssignments.filter(
        (assignment) => assignment.id !== action.meta.arg,
      );
      state.loading = false;
      state.error = null;
    });

    builder.addCase(DeleteAssignment.rejected, (state, action) => {
      state.loading = false;
      state.error = action.payload as string;
    });

    builder.addCase(fetchTeacherAssignments.pending, (state) => {
      state.loading = true;
      state.error = null;
    });

    builder.addCase(
      fetchTeacherAssignments.fulfilled,
      (state, action: PayloadAction<IAssignment[]>) => {
        state.teacherAssignments = action.payload;
        state.loading = false;
        state.error = null;
      },
    );

    builder.addCase(fetchTeacherAssignments.rejected, (state, action) => {
      state.loading = false;
      state.teacherAssignments = [];
      state.error = action.payload as string;
    });

    builder.addCase(TotalAssignment.pending, (state) => {
      state.loading = true;
      state.error = null;
    });

    builder.addCase(
      TotalAssignment.fulfilled,
      (state, action: PayloadAction<TotalAssignmentResponse>) => {
        state.loading = false;
        state.totalAssignments = action.payload.total_assignments;
        state.error = null;
      },
    );

    builder.addCase(TotalAssignment.rejected, (state, action) => {
      state.loading = false;
      state.error = action.payload as string;
    });
  },
});

export default assignmentSlice.reducer;
