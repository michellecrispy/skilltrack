export interface User {
  id: string;
  name: string;
  email: string;
}

export interface AuthSession {
  user: User;
  csrf_token: string;
}

export interface RegisterInput {
  name: string;
  email: string;
  password: string;
}
