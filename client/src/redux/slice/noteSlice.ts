import { axiosClient } from "@/helper/axiosClient";
import type { NoteState } from "@/types/note";
import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import type { PayloadAction } from "@reduxjs/toolkit";
import { AxiosError } from "axios";

export const teacherNotes = createAsyncThunk(
  "notes/teacher-notes",
  async (_, thunkApi) => {
    try {
      const response = await axiosClient.get("/notes/");
      return response.data;
    } catch (error: unknown) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ?? error.message ?? "Fetching notes failed"
        );
      }
      return thunkApi.rejectWithValue("Fetching notes failed");
    }
  }
);

export const teachersGetNoteById = createAsyncThunk(
  "notes/teacher-get-note-by-id",
  async (id: string, thunkApi) => {
    try {
      const response = await axiosClient.get(`/notes/${id}`);
      return response.data;
    } catch (error: unknown) {
      if (error instanceof AxiosError) {
        return thunkApi.rejectWithValue(
          error.response?.data?.detail ?? error.message ?? "Fetching note by ID failed"
        );
      }
      return thunkApi.rejectWithValue("Fetching note by ID failed");
    }
  }
);

export const deleteNoteById = createAsyncThunk("notes/delete-note-by-id", async (id: string, thunkApi) => {
  try {
    const response = await axiosClient.delete(`/notes/${id}`);
    return response.data;
  } catch (error: unknown) {
    if (error instanceof AxiosError) {
      return thunkApi.rejectWithValue(
        error.response?.data?.detail ?? error.message ?? "Deleting note by ID failed"
      );
    }
    return thunkApi.rejectWithValue("Deleting note by ID failed");
  }
})

export const studentJoinGroupNote = createAsyncThunk("notes/student-join-group-note", async (_ , thunkApi) => {
  try {
    const response = await axiosClient.get("/notes/student")
    return response.data;
  } catch (error: unknown) {
    if (error instanceof AxiosError) {
      return thunkApi.rejectWithValue(
        error.response?.data?.detail ?? error.message ?? "Joining group note failed"
      );
    }
    return thunkApi.rejectWithValue("Joining group note failed");
  }
})



interface NoteSliceState {
  notes: NoteState[];
  currentNote: NoteState | null;
  count?: number;
  loading: boolean;
  error: string | null;
}

const initialState: NoteSliceState = {
  notes: [],
  currentNote: null,
  count: 0,
  loading: false,
  error: null,
};

const noteSlice = createSlice({
  name: "note",
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder.addCase(teacherNotes.pending, (state) => {
      state.loading = true;
      state.error = null;
    });
    builder.addCase(
      teacherNotes.fulfilled,
      (state, action:PayloadAction<{ count: number; notes: NoteState[] }>) => {
        state.notes = action.payload.notes;
        state.count = action.payload.count;
        state.loading = false;
        state.error = null;
      }
    );
    builder.addCase(teacherNotes.rejected, (state, action) => {
      state.loading = false;
      state.error = action.payload as string;
    });
    builder.addCase(teachersGetNoteById.pending, (state) => {
      state.loading = true;
      state.error = null;
    });

    builder.addCase(teachersGetNoteById.fulfilled, (state, action) => {
      state.currentNote = action.payload;
      state.loading = false;
      state.error = null;
    });
    builder.addCase(teachersGetNoteById.rejected, (state, action) => {
      state.loading = false;
      state.error = action.payload as string;
    });

    builder.addCase(studentJoinGroupNote.pending, (state) => {
      state.loading = true;
      state.error = null;
    });
    builder.addCase(studentJoinGroupNote.fulfilled, (state, action) => {
      state.notes = action.payload.notes;
      state.count = action.payload.count;
      state.loading = false;
      state.error = null;
    });

    builder.addCase(studentJoinGroupNote.rejected, (state, action) => {
      state.loading = false;
      state.error = action.payload as string;
    });

    builder.addCase(deleteNoteById.fulfilled, (state, action) => {
      const deletedId = action.meta.arg;
      state.notes = state.notes.filter((n) => n.id !== deletedId);
      if (state.count && state.count > 0) state.count -= 1;
    });
  },
});

export default noteSlice.reducer;
