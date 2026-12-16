import { configureStore, combineReducers } from "@reduxjs/toolkit";
import {
  persistStore,
  persistReducer,
  FLUSH,
  REHYDRATE,
  PAUSE,
  PERSIST,
  PURGE,
  REGISTER,
} from "redux-persist";
import storage from "redux-persist/lib/storage";

// Import slices
import authSlice from "./slice/authSlice";
import teacherSlice from "./slice/tSlice";
import noteSlice from "./slice/noteSlice";
import interviewSlice from "./slice/interviewSlice";
import docsSlice from "./slice/docsSlice";
import dashboardSlice from "./slice/dashboardSlice";
import assignmentSlice from "./slice/assignmentSlice";
import submissionSlice from "./slice/submissionSlice";
import chatSlice from "./slice/chatSlice";
import subscriptionSlice from "./slice/subscriptionSlice";
import documentQASlice from "./slice/documentQASlice";

// Combine reducers
const appReducer = combineReducers({
  auth: authSlice,
  teachers: teacherSlice,
  assignments: assignmentSlice,
  dashboard: dashboardSlice,
  submissions: submissionSlice,
  interview: interviewSlice,
  notes: noteSlice,
  docs: docsSlice,
  chat: chatSlice,
  subscription: subscriptionSlice,
  documentQA: documentQASlice,
});

const rootReducer: typeof appReducer = (state, action) => {
  if (
    action.type === "auth/logout/fulfilled" ||
    action.type === "auth/sessionExpired"
  ) {
    return appReducer(undefined, action);
  }
  return appReducer(state, action);
};

// Persist config — persist only auth data
const persistConfig = {
  key: "root",
  storage,
  whitelist: ["auth"],
};

// Create persisted reducer
const persistedReducer = persistReducer(persistConfig, rootReducer);

//  Configure store
export const store = configureStore({
  reducer: persistedReducer,
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        ignoredActions: [FLUSH, REHYDRATE, PAUSE, PERSIST, PURGE, REGISTER],
      },
    }),
  devTools: process.env.NODE_ENV !== "production",
});

// Create persistor
export const persistor = persistStore(store);

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
